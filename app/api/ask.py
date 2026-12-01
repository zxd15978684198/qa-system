"""`POST /api/ask`：编排一次问答（技术文档 C1 / §7）。

顺序：模型 → 闸门 → 执行（失败回灌重试一次）→ 图表 → 12 键响应。
路由层不出现任何 SQL 字面量（AGENTS.md R-7）。
"""

from __future__ import annotations

import logging
import time
import uuid

from fastapi import APIRouter, Request
from pydantic import BaseModel, Field

from app.config import settings
from app.core import chart_selector, executor, llm_client, sql_guard

log = logging.getLogger(__name__)
router = APIRouter()

ERROR_CODES = {
    "NOT_DATA_QUESTION": "这不是一个可以查询文献数据的问题",
    "SQL_REJECTED": "生成的 SQL 未通过只读检查",
    "SQL_EXEC_FAILED": "SQL 执行失败",
    "MODEL_OUTPUT_INVALID": "模型没有按要求返回结构",
    "TIMEOUT": "查询超时",
}


class AskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=500)
    session_id: str | None = None


def _error(code: str, detail: str, started: float, retried: bool, reason: str | None = None) -> dict:
    return {
        "ok": False,
        "error": {
            "code": code,
            "reason": reason or code,
            "message": ERROR_CODES.get(code, "未知错误"),
            "detail": detail,
        },
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
        "retried": retried,
    }


@router.post("/api/ask")
def ask(req: AskRequest, request: Request) -> dict:
    started = time.perf_counter()
    snapshot = request.app.state.snapshot
    schema_text = snapshot.to_prompt_text()
    sid = req.session_id or f"s-{uuid.uuid4().hex[:8]}"
    retried = False

    try:
        payload, tokens = llm_client.ask(req.question, schema=schema_text)
    except llm_client.ModelOutputInvalid as exc:
        return _error("MODEL_OUTPUT_INVALID", str(exc), started, retried)

    if not payload.get("success"):
        return _error(
            "NOT_DATA_QUESTION",
            str(payload.get("message") or "模型判定为非数据问题"),
            started,
            retried,
        )

    sql = str(payload.get("sql") or "")
    guard = sql_guard.check(sql, snapshot)
    if not guard.ok:
        return _error("SQL_REJECTED", guard.detail, started, retried, guard.reason)

    assumed = [str(a) for a in (payload.get("assumed") or [])]
    if guard.clamped:
        assumed.append(f"已把模型给的行数上限改为 {settings.row_limit}")

    result = None
    last_error = ""
    for attempt in range(settings.max_self_retry + 1):
        try:
            result = executor.run(guard.sql, snapshot)
            break
        except executor.ExecError as exc:
            last_error = exc.detail
            if attempt >= settings.max_self_retry:
                code = "TIMEOUT" if exc.code == "TIMEOUT" else "SQL_EXEC_FAILED"
                return _error(code, last_error, started, retried)
            retried = True
            log.info("执行失败，回灌重试一次：%s", last_error)
            try:
                payload, tokens = llm_client.ask(req.question, error=last_error, schema=schema_text)
            except llm_client.ModelOutputInvalid as exc:
                return _error("MODEL_OUTPUT_INVALID", str(exc), started, retried)
            if not payload.get("success"):
                return _error("NOT_DATA_QUESTION", "修正后模型判定为非数据问题", started, retried)
            guard = sql_guard.check(str(payload.get("sql") or ""), snapshot)
            if not guard.ok:
                return _error("SQL_REJECTED", guard.detail, started, retried, guard.reason)

    assert result is not None  # 走到这里必然有结果
    if result.truncated:
        assumed.append(f"结果超过 {settings.row_limit} 行，已截断")
    chart = chart_selector.choose(result.columns, result.rows)
    brief = str(payload.get("brief") or "")
    log.info("ask ok: session=%s rows=%s retried=%s", sid, result.row_count, retried)

    return {
        "ok": True,
        "sql": guard.sql,
        "columns": [{"name": c.name, "label": c.label, "type": c.type} for c in result.columns],
        "rows": result.rows,
        "row_count": result.row_count,
        "truncated": result.truncated,
        "chart": chart,
        "brief": brief,
        "assumed": assumed,
        "elapsed_ms": int((time.perf_counter() - started) * 1000),
        "tokens": tokens,
        "retried": retried,
    }
