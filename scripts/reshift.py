"""把演示数据的时间平移到今天，让「最近 7 天 / 本月 / 上月」重新成立。

为什么需要：`db/init.sql` 里的时间基于**导入那一刻**的 NOW()，之后固定不变。
导入后第 3 天「最近 7 天」只剩 6 个点，第 5 天只剩 4 个点（见技术文档 §12 L5）。

为什么不在 init.sql 里改：`db/init.sql` 是冻结的（AGENTS.md R-4），
所有验收数字以它为准。这里改的是**库里的数据**，不是脚本文件。

为什么不放在应用启动期：应用只用 reader（AGENTS.md R-3），没有写权限。
这个脚本用 root，是唯一被允许写库的地方。

用法：
    python scripts/reshift.py            # 平移并打印前后对比
    python scripts/reshift.py --dry-run  # 只看要移多少天，不改
"""

from __future__ import annotations

import argparse
import os
import sys

import pymysql
from dotenv import load_dotenv

load_dotenv()

TABLES = [
    ("search_log", "search_time"),
    ("user_behavior", "create_time"),
]

# 最近 N 天要几个点才算「能演示」
WANT_POINTS = 7


def connect_root():
    return pymysql.connect(
        host=os.getenv("DSN_HOST", "127.0.0.1"),
        port=int(os.getenv("MYSQL_PORT", "3307")),
        user="root",
        password=os.getenv("MYSQL_ROOT_PASSWORD", ""),
        database=os.getenv("MYSQL_DATABASE", "askdata"),
        charset="utf8mb4",
    )


def window_points(cur) -> tuple[int, str | None, str | None]:
    """返回（最近 7 天的日期点数, 最早一天, 最晚一天）。

    口径与 `app/core/schema_provider.py::_WINDOW_SQL` 完全一致：
    上界是 CURDATE()，**未来日期不算**。init.sql 的 MOD(...,14) 小时偏移
    会让导入当天的一部分记录落到次日，若不设上界会把未来的点也算进来，
    造成「看起来 8 个点其实今天只有 7 个」的误判。
    """
    cur.execute(
        """
        SELECT COUNT(DISTINCT DATE(search_time)), MIN(DATE(search_time)), MAX(DATE(search_time))
        FROM search_log
        WHERE DATE(search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE()
        """
    )
    return cur.fetchone()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true", help="只算要移几天，不改数据")
    args = ap.parse_args()

    with connect_root() as conn, conn.cursor() as cur:
        points, first_day, last_day = window_points(cur)
        points = int(points or 0)
        print(f"当前状态：最近 7 天 {points} 个日期点（{first_day} ~ {last_day}）")

        if points >= WANT_POINTS:
            print(f"已经是 {WANT_POINTS} 个点，不需要平移。")
            return 0

        # 要移多少天：让「最新一天」正好是今天。
        # 注意：init.sql 的 MOD(...,14) 会把导入当天的一部分记录落到「明天」，
        # 所以 MAX(DATE()) 可能等于 CURDATE()+1，此时 shift 为负（把未来点拉回来）。
        cur.execute(
            """
            SELECT DATEDIFF(
                CURDATE(),
                (SELECT MAX(DATE(search_time)) FROM search_log)
            )
            """
        )
        shift = int(cur.fetchone()[0] or 0)
        if shift < 0:
            print(f"数据里有未来日期（最新 {last_day} 早于今天？），shift={shift:+d} 将把未来点拉回今天。")
        print(f"需要把数据整体平移 {shift:+d} 天（让最新一天落到今天）")

        if args.dry_run:
            print("--dry-run：未改动。")
            return 0

        for table, col in TABLES:
            cur.execute(
                f"UPDATE {table} SET {col} = DATE_ADD({col}, INTERVAL %s DAY)",  # noqa: S608 - 表名来自常量
                (shift,),
            )
            print(f"  {table}.{col} 平移 {cur.rowcount} 行")
        conn.commit()

        points2, first2, last2 = window_points(cur)
        print(f"平移后：最近 7 天 {points2} 个日期点（{first2} ~ {last2}）")

        if int(points2 or 0) < WANT_POINTS:
            print(f"警告：平移后仍不足 {WANT_POINTS} 个点，建议重导（docker compose down -v && up -d）。")
            return 1
        print("完成。")
        return 0


if __name__ == "__main__":
    sys.exit(main())
