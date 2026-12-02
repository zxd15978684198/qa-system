"""模型客户端：唯一替换点。`STUB_MODE=1` 时不联网，按关键词返回固定合法 SQL。

真实模式走 OpenAI 兼容的 `/chat/completions`。两种模式返回同一种结构。
"""

from __future__ import annotations

import json
import logging
import re
import time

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
    headers = {
        "Authorization": f"Bearer {settings.api_key}",
        # 网关按 UA 做风控：httpx 默认 UA 会被 403（error code: 1010），
        # 实测 curl/8.5.0 可通（见 docs/poc/POC-04-model.md）
        "User-Agent": "curl/8.5.0",
    }

    resp = _post_with_retry(url, body, headers)
    try:
        data = resp.json()
    except ValueError as exc:
        raise ModelOutputInvalid(f"模型返回的不是 JSON：{exc}") from exc

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    return _extract_json(text), {
        "input": int(usage.get("prompt_tokens", 0)),
        "output": int(usage.get("completion_tokens", 0)),
    }


def _post_with_retry(url: str, body: dict, headers: dict) -> httpx.Response:
    """POST 一次，遇 429/5xx 退避重试。

    为什么需要：模型网关对同一 key 有速率限制，实测 12 次里 5 次拿到 429，
    每次都在 1.2 秒内返回——这不是模型「没按要求返回结构」，是服务端忙。
    原实现直接把它包装成 `MODEL_OUTPUT_INVALID`（文案「模型没有按要求返回结构」），
    用户会以为是自己问法的问题，而正确做法是等一下重发。

    只重试瞬时错误：429（限流）与 5xx（服务端故障）。
    401/400/403 这类确定性错误重试也不会变好，直接抛。
    """
    last_exc: Exception | None = None
    for attempt in range(settings.llm_retry_times + 1):
        try:
            resp = httpx.post(url, json=body, headers=headers, timeout=settings.llm_timeout_s)
            resp.raise_for_status()
            return resp
        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status != 429 and not (500 <= status < 600):
                raise ModelOutputInvalid(_describe_http_error(exc)) from exc
            last_exc = exc
            if attempt >= settings.llm_retry_times:
                break
            # 指数退避：0.6s / 1.2s / 2.4s
            delay = settings.llm_retry_backoff_s * (2**attempt)
            log.warning("模型网关 %s，%.1fs 后重试（第 %d/%d 次）", status, delay, attempt + 1, settings.llm_retry_times)
            time.sleep(delay)
        except httpx.HTTPError as exc:
            # 连接超时、DNS 失败等：也属于瞬时，同样重试
            last_exc = exc
            if attempt >= settings.llm_retry_times:
                break
            delay = settings.llm_retry_backoff_s * (2**attempt)
            log.warning("模型调用异常 %s，%.1fs 后重试（第 %d/%d 次）", exc, delay, attempt + 1, settings.llm_retry_times)
            time.sleep(delay)

    raise ModelOutputInvalid(_describe_http_error(last_exc)) from last_exc


def _describe_http_error(exc: Exception | None) -> str:
    """把 httpx 的英文异常翻成用户能懂的一句话，并保留原始状态码便于排查。"""
    if isinstance(exc, httpx.HTTPStatusError):
        status = exc.response.status_code
        if status == 429:
            return "模型服务繁忙（429 限流），请稍后再问一次"
        if 500 <= status < 600:
            return f"模型服务暂时不可用（{status}），请稍后再试"
        if status in (401, 403):
            return f"模型服务鉴权失败（{status}），请检查 .env 里的 OPENAI_API_KEY"
        return f"模型调用失败（{status}）：{exc}"
    if isinstance(exc, httpx.TimeoutException):
        return f"模型调用超时（{settings.llm_timeout_s:.0f} 秒），请稍后再试"
    return f"模型调用失败：{exc}"


def looks_like_sql(payload: dict) -> bool:
    return bool(payload.get("sql")) and bool(re.search(r"\bselect\b", str(payload["sql"]), re.I))
