"""模型客户端：唯一替换点。`STUB_MODE=1` 时不联网，按关键词返回固定合法 SQL。

真实模式走 OpenAI 兼容的 `/chat/completions`。两种模式返回同一种结构。
"""

from __future__ import annotations

import json
import logging
import re

import httpx

from app.config import settings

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
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise ModelOutputInvalid("输出里没有 JSON 对象")
    try:
        payload = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise ModelOutputInvalid(f"JSON 解析失败：{exc}") from exc
    if not isinstance(payload, dict) or "success" not in payload:
        raise ModelOutputInvalid("JSON 缺少 success 字段")
    return payload


def _prompt(question: str, error: str | None, schema: str = "") -> list[dict]:
    rules = (
        "只输出一个 JSON 对象，不要解释。\n"
        '成功：{"success":true,"sql":"<MySQL 查询>","tables":["表名"],"brief":"一句话中文说明",'
        '"assumed":["你在条件不明时做的假设"]}\n'
        '失败：{"success":false,"message":"原因"}\n'
        "规则：只能生成只读 SELECT；不要自己加 LIMIT；与文献数据无关的问题回 success:false。\n"
        "**只能使用下面列出的表和字段，字段名必须逐字照抄，不许臆造（如 created_at、discipline 都不存在）**：\n"
        f"{schema}\n"
        "**口径提示**：`doc.downloads` 是文献自身的累计下载量（整数列），问「下载量」时直接用它，不要去 `user_behavior` 里数行为条数；`user_behavior.behavior_type` 的取值是中文（下载/收藏/检索/浏览），不是 download/favorite；`doc.subject` 是学科列，没有 discipline 列。"
    )
    user = f"问题：{question}"
    if error:
        user += f"\n上一次执行失败：{error}\n请修正后重新给出 JSON。"
    return [{"role": "system", "content": rules}, {"role": "user", "content": user}]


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
        "messages": _prompt(question, error, schema),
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
