"""JSON 行日志（技术文档 §9 NFR-5）：一次问答一行，便于事后 grep。

只记问句、SQL、耗时、错误码——**不记用户隐私**（无姓名、无 IP）。
"""

from __future__ import annotations

import json
import logging
import sys
from datetime import datetime, timezone

log = logging.getLogger("ask")


def setup(level: int = logging.INFO) -> None:
    """把 `ask` logger 的输出改成 JSON 行。重复调用安全。"""
    if getattr(setup, "_done", False):
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    log.addHandler(handler)
    log.setLevel(level)
    log.propagate = False
    setup._done = True  # type: ignore[attr-defined]


def ask_line(
    *,
    question: str,
    sql: str | None,
    ok: bool,
    error_code: str | None,
    elapsed_ms: int,
    retried: bool,
    row_count: int | None,
) -> None:
    record = {
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "event": "ask",
        "question": question,
        "sql": sql,
        "ok": ok,
        "error_code": error_code,
        "elapsed_ms": elapsed_ms,
        "retried": retried,
        "row_count": row_count,
    }
    log.info(json.dumps(record, ensure_ascii=False))
