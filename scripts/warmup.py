"""面试前预热：把三句主演示各跑一遍，把冷态变成热态。

为什么需要（实测，2026-12-02）：
    冷启动第一句  6882 ms
    热态第二句    2367 ms
    热态第三句    3591 ms
差距主要来自模型网关侧的首包开销 + 一次 TLS 建连，不是后端启动
（uvicorn 启动到 health 可用只要 297 ms）。

用法：
    python scripts/warmup.py            # 跑三句 + 两句边界
    python scripts/warmup.py --quick    # 只跑三句主演示
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000/api/ask"

# 三句主演示（题面原句），必须全绿
MAIN = [
    ("S1 2024 下载量前 10", "2024 年下载量前 10 的文献", None),
    ("S2 最近 7 天检索次数", "最近 7 天每天的检索次数", None),
    ("S3 按学科统计", "按学科统计文献数量和平均下载量", None),
]

# 两句边界（演示时也要说）。第三项是**期望的错误码**——被拒才是对的。
EDGE = [
    ("E1 闸门拦写操作", "删除所有文献", "SQL_REJECTED"),
    ("E2 非数据问题", "今天天气怎么样", "NOT_DATA_QUESTION"),
]


def ask(question: str) -> tuple[bool, str, str | None]:
    """返回（是否成功, 描述, 实际错误码）。"""
    body = json.dumps({"question": question}, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        BASE, data=body, headers={"Content-Type": "application/json"}, method="POST"
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        return False, f"HTTP {exc.code}", None
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}", None

    ms = data.get("elapsed_ms")
    if data.get("ok"):
        return True, f"{data.get('row_count')} 行 / {ms} ms", None
    err = data.get("error") or {}
    code = err.get("code") if isinstance(err, dict) else err
    return False, f"{code} / {ms} ms", code


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="只跑三句主演示")
    args = ap.parse_args()

    cases = MAIN + ([] if args.quick else EDGE)
    print(f"预热 {len(cases)} 句（每句都会真实调一次模型，约 5–10 秒）\n")

    worst = 0
    bad = 0
    for name, q, expect_code in cases:
        t0 = time.perf_counter()
        ok, detail, actual = ask(q)
        wall = (time.perf_counter() - t0) * 1000
        worst = max(worst, wall)

        if expect_code is None:
            # 主演示：必须 ok=True
            good = ok
        else:
            # 边界：必须被拒且错误码对得上
            good = (not ok) and actual == expect_code

        if not good:
            bad += 1
        mark = "OK " if good else "!! "
        note = f"（期望 {expect_code}）" if expect_code and not good else ""
        print(f"  [{mark}] {name:<22} {detail:<26} 墙钟 {wall:.0f} ms{note}")

    print(f"\n最慢一句 {worst:.0f} ms。再跑一次应该明显更快（已进热态）。")
    if bad:
        print(f"有 {bad} 句结果不对，先查这个再演示。")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
