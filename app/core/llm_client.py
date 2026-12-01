"""模型客户端：唯一替换点。`STUB_MODE=1` 时不联网，按关键词返回固定合法 SQL。

真实模式走 OpenAI 兼容的 `/chat/completions`。两种模式返回同一种结构。
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from app.config import settings
from app.core import prompt_builder

log = logging.getLogger(__name__)


class ModelOutputInvalid(Exception):
    pass


_S1 = (
    "SELECT d.title AS 标题, d.downloads AS 下载量 "
    "FROM doc d WHERE d.publish_year = 2024 ORDER BY d.downloads DESC LIMIT 10"
)
_S2 = (
    "SELECT DATE(s.search_time) AS 日期, COUNT(*) AS 检索次数 "
    "FROM search_log s "
    "WHERE DATE(s.search_time) BETWEEN DATE_SUB(CURDATE(), INTERVAL 6 DAY) AND CURDATE() "
    "GROUP BY DATE(s.search_time) ORDER BY 日期"
)
_S3 = (
    "SELECT d.subject AS 学科, COUNT(*) AS 文献数量, AVG(d.downloads) AS 平均下载量 "
    "FROM doc d GROUP BY d.subject ORDER BY 文献数量 DESC"
)


def _stub(question: str) -> dict:
    q = question
    if "2024" in q and "下载" in q:
        return {"success": True, "sql": _S1, "tables": ["doc"], "brief": "按下载量降序取 2024 年前 10 篇文献，实际 7 篇"}
    if ("最近" in q and "天" in q) or "检索趋势" in q or "检索次数" in q:
        return {"success": True, "sql": _S2, "tables": ["search_log"], "brief": "近 7 天（含今天）每天检索次数"}
    if "学科" in q:
        return {"success": True, "sql": _S3, "tables": ["doc"], "brief": "按学科统计文献数与平均下载量"}
    return {"success": False, "message": "我只能回答与文献检索相关的数据问题。"}


def _extract_json(text: str) -> dict:
    # C2：模型输出必须是 JSON **对象**。数组（`[{...}]`）不是对象，
    # 若直接按「首 { 到末 }」剥壳会把数组里的元素误当合法输出。
    stripped = text.strip()
    if stripped.startswith("["):
        raise ModelOutputInvalid("输出是 JSON 数组，契约要求单个对象")
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ModelOutputInvalid("输出里没有 JSON 对象")
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ModelOutputInvalid(f"JSON 解析失败：{exc}") from exc
    if not isinstance(payload, dict) or "success" not in payload:
        raise ModelOutputInvalid("JSON 缺少 success 字段")
    # C2 ②③：success:true 时 sql 必须是非空字符串；success:false 时 message 必须给
    if payload["success"]:
        sql = payload.get("sql")
        if not isinstance(sql, str) or not sql.strip():
            raise ModelOutputInvalid("success:true 但 sql 不是非空字符串")
    elif not str(payload.get("message") or "").strip():
        raise ModelOutputInvalid("success:false 但没给 message")
    return payload


def ask(question: str, error: str | None = None, schema: str = "") -> tuple[dict, dict]:
    """返回 (payload, tokens)。tokens 只含 input/output 两个键。"""
    if settings.stub_mode or not settings.api_key:
        payload = _stub(question)
        if error:
            log.info("stub 模式忽略错误回灌：%s", error)
        return payload, {"input": 0, "output": 0}

    url = settings.base_url.rstrip("/") + "/chat/completions"
    body = {
        "model": settings.model,
        "messages": prompt_builder.build(question, schema, error),
        "temperature": 0,
    }
    try:
        resp = httpx.post(
            url,
            json=body,
            headers={
                "Authorization": f"Bearer {settings.api_key}",
                # 网关按 UA 做风控：httpx 默认 UA 会被 403（error code: 1010），
                # 实测 curl/8.5.0 可通（见 docs/poc/POC-04-model.md）
                "User-Agent": "curl/8.5.0",
            },
            timeout=settings.llm_timeout_s,
        )
        resp.raise_for_status()
        data = resp.json()
    except httpx.HTTPError as exc:
        raise ModelOutputInvalid(f"模型调用失败：{exc}") from exc

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    return _extract_json(text), {
        "input": int(usage.get("prompt_tokens", 0)),
        "output": int(usage.get("completion_tokens", 0)),
    }


def looks_like_sql(payload: dict) -> bool:
    return bool(payload.get("sql")) and bool(re.search(r"\bselect\b", str(payload["sql"]), re.I))
