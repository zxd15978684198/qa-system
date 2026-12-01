"""Schema 快照：启动期读一次 `information_schema.columns`（R-2 的唯一例外）。

运行期不连库，只读这份内存快照。
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

import pymysql

from app.config import settings
from app.core.schema_labels import FIELD_COUNT, LABELS

log = logging.getLogger(__name__)

_SQL_COLUMNS = """
SELECT TABLE_NAME, COLUMN_NAME
FROM information_schema.COLUMNS
WHERE TABLE_SCHEMA = %s
ORDER BY TABLE_NAME, ORDINAL_POSITION
"""


@dataclass(frozen=True)
class SchemaSnapshot:
    """表 → 字段集合。字段名一律小写。"""

    tables: dict[str, frozenset[str]] = field(default_factory=dict)

    @property
    def field_count(self) -> int:
        return sum(len(v) for v in self.tables.values())

    def has_table(self, name: str) -> bool:
        return name.lower() in self.tables

    def has_column(self, table: str, column: str) -> bool:
        return column.lower() in self.tables.get(table.lower(), frozenset())

    def any_table_has(self, column: str) -> bool:
        col = column.lower()
        return any(col in cols for cols in self.tables.values())

    def label(self, table: str, column: str) -> str:
        return LABELS.get(table.lower(), {}).get(column.lower(), column)

    def to_prompt_text(self) -> str:
        """给模型看的表结构：`表(字段 中文名, ...)` 一行一表。

        字段名逐字来自 information_schema（模型必须照抄），中文名来自
        `schema_labels.LABELS`（帮模型理解语义，例如 downloads 是「下载量」）。
        """
        lines = []
        for table in sorted(self.tables):
            parts = []
            for name in sorted(self.tables[table]):
                zh = self.label(table, name)
                parts.append(f"{name} {zh}" if zh and zh != name else name)
            lines.append(f"- {table}({', '.join(parts)})")
        return "\n".join(lines)


def connect():
    """唯一建连入口（供 schema_provider 与 executor 复用同一份参数）。"""
    return pymysql.connect(
        host=settings.dsn_host,
        port=settings.dsn_port,
        user=settings.dsn_user,
        password=settings.dsn_password,
        database=settings.db_name,
        charset="utf8mb4",
        connect_timeout=5,
        read_timeout=settings.exec_timeout_ms / 1000 + 5,
        write_timeout=settings.exec_timeout_ms / 1000 + 5,
        autocommit=True,
    )


def load_snapshot() -> SchemaSnapshot:
    with connect() as conn, conn.cursor() as cur:
        cur.execute(_SQL_COLUMNS, (settings.db_name,))
        rows = cur.fetchall()
    tables: dict[str, set[str]] = {}
    for table, column in rows:
        tables.setdefault(str(table).lower(), set()).add(str(column).lower())
    snap = SchemaSnapshot({k: frozenset(v) for k, v in tables.items()})
    log.info("schema snapshot: %s tables / %s fields", len(snap.tables), snap.field_count)
    # 只比总数是不够的：两边都是 25 时，字段名全错也发现不了（真实踩过）。
    # 逐表比字段集合，缺一个、多一个都让启动失败。
    problems: list[str] = []
    if set(snap.tables) != set(LABELS):
        problems.append(f"表不一致：库 {sorted(snap.tables)} vs 标签 {sorted(LABELS)}")
    for table in sorted(set(snap.tables) & set(LABELS)):
        db_cols, label_cols = set(snap.tables[table]), set(LABELS[table])
        if db_cols != label_cols:
            missing = sorted(db_cols - label_cols)
            extra = sorted(label_cols - db_cols)
            problems.append(f"{table}: 标签缺 {missing}，标签多 {extra}")
    if problems:
        raise RuntimeError("标签表与真实库不一致 → " + "；".join(problems))
    return snap


# 演示数据按导入时刻相对生成 40 天，可用窗口只有「导入当天 + 次日」。
# 第 3 天起「最近 7 天」的点数会从 7 掉到 6、5、4……（实测衰减曲线见 docs/DEMO.md §6）。
# 这里只做检测与告警，不自动重导：重导会清库，属于破坏性操作，必须由人决定。
_WINDOW_SQL = """
SELECT COUNT(DISTINCT DATE(search_time)),
       MIN(DATE(search_time)),
       MAX(DATE(search_time)),
       CURDATE()
FROM search_log
WHERE DATE(search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE()
"""


def check_demo_window() -> dict:
    """返回演示数据窗口状态。不抛异常——数据过期不该让服务起不来。"""
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute(_WINDOW_SQL)
            points, first_day, last_day, today = cur.fetchone()
    except Exception as exc:  # noqa: BLE001 - 启动期检测失败只告警
        log.warning("演示数据窗口检测失败：%s", exc)
        return {"ok": False, "points": 0, "reason": f"检测失败：{exc}"}

    points = int(points or 0)
    ok = points == 7
    if ok:
        log.info("演示数据窗口正常：最近 7 天 %s 个日期点（%s ~ %s）", points, first_day, last_day)
    else:
        log.warning(
            "演示数据窗口已衰减：最近 7 天只有 %s 个日期点（%s ~ %s，今天 %s）。"
            "重导命令：docker compose down -v && docker compose up -d",
            points, first_day, last_day, today,
        )
    return {
        "ok": ok,
        "points": points,
        "first_day": str(first_day) if first_day else None,
        "last_day": str(last_day) if last_day else None,
        "today": str(today) if today else None,
    }
