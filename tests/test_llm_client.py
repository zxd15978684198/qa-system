"""C2 模型输出契约：6 类畸形必拒（另加 2 条 sql 校验）+ 3 类包裹必剥（技术文档 §4.2）。

不联网：monkeypatch `httpx.post` 与 `settings`（frozen dataclass，用 replace 造副本）。
"""

from __future__ import annotations

import dataclasses
import json

import pytest

from app.config import settings as real_settings
from app.core import llm_client

SCHEMA = "表 doc(title, downloads)"


class _Resp:
    def __init__(self, text: str):
        self._text = text

    def raise_for_status(self):
        return None

    def json(self):
        return {
            "choices": [{"message": {"content": self._text}}],
            "usage": {"prompt_tokens": 10, "completion_tokens": 5},
        }


def _patch(monkeypatch, text: str):
    """让 llm_client 走真分支（非 stub），但 HTTP 返回固定文本。"""
    monkeypatch.setattr(
        llm_client,
        "settings",
        dataclasses.replace(real_settings, stub_mode=False, api_key="test-key"),
    )
    monkeypatch.setattr(llm_client.httpx, "post", lambda *a, **k: _Resp(text))


# ---------- 6 类畸形：必须抛 ModelOutputInvalid ----------

MALFORMED = [
    ("空串", ""),
    ("纯文本", "抱歉，我无法回答这个问题。"),
    ("JSON 数组", '[{"success": true, "sql": "SELECT 1"}]'),
    ("null", "null"),
    ("截断的 JSON", '{"success": true, "sql": "SELECT title FROM doc"'),
    ("缺 success 字段", '{"sql": "SELECT title FROM doc"}'),
    ("success 但 sql 为空", '{"success": true, "sql": ""}'),
    ("success 但 sql 不是字符串", '{"success": true, "sql": 123}'),
]


@pytest.mark.parametrize("label,text", MALFORMED, ids=[m[0] for m in MALFORMED])
def test_malformed_raises(monkeypatch, label, text):
    _patch(monkeypatch, text)
    with pytest.raises(llm_client.ModelOutputInvalid):
        llm_client.ask("测试问句", schema=SCHEMA)


# ---------- 3 类包裹：必须剥出 JSON ----------

GOOD = '{"success": true, "sql": "SELECT title FROM doc", "tables": ["doc"], "brief": "b", "assumed": []}'

WRAPPED = [
    ("代码围栏", "```json\n" + GOOD + "\n```"),
    ("前后有解释文字", "好的，结果如下：\n" + GOOD + "\n希望有帮助。"),
    ("前后都有围栏和文字", "分析：\n```json\n" + GOOD + "\n```\n以上。"),
]


@pytest.mark.parametrize("label,text", WRAPPED, ids=[w[0] for w in WRAPPED])
def test_wrapped_is_unwrapped(monkeypatch, label, text):
    _patch(monkeypatch, text)
    payload, tokens = llm_client.ask("测试问句", schema=SCHEMA)
    assert payload["success"] is True
    assert payload["sql"] == "SELECT title FROM doc"
    assert tokens == {"input": 10, "output": 5}


def test_failure_payload_passes_through(monkeypatch):
    """success:false 是合法输出，不该被当成畸形。"""
    _patch(monkeypatch, json.dumps({"success": False, "message": "这不是数据问题"}, ensure_ascii=False))
    payload, _ = llm_client.ask("今天天气", schema=SCHEMA)
    assert payload["success"] is False
    assert payload["message"] == "这不是数据问题"


def test_stub_mode_returns_fixed_sql(monkeypatch):
    """STUB_MODE=1 时按关键词返回固定 SQL，不联网。"""
    monkeypatch.setattr(llm_client, "settings", dataclasses.replace(real_settings, stub_mode=True))
    payload, tokens = llm_client.ask("2024 年下载量前 10 的文献", schema=SCHEMA)
    assert payload["success"] is True
    assert "doc" in payload["sql"]
    assert tokens == {"input": 0, "output": 0}


# ---------- 429 限流：必须重试，耗尽后给人话 ----------


class _RateLimited:
    """模拟网关 429。"""

    def raise_for_status(self):
        raise llm_client.httpx.HTTPStatusError(
            "Client error '429 Too Many Requests'",
            request=llm_client.httpx.Request("POST", "https://example/chat/completions"),
            response=llm_client.httpx.Response(429),
        )

    def json(self):
        return {}


def _patch_sequence(monkeypatch, responses):
    """按顺序返回预置响应，记录调用次数。"""
    calls = {"n": 0}

    def _fake_post(*a, **k):
        i = calls["n"]
        calls["n"] += 1
        return responses[min(i, len(responses) - 1)]

    monkeypatch.setattr(
        llm_client,
        "settings",
        dataclasses.replace(
            real_settings, stub_mode=False, api_key="test-key", llm_retry_times=3, llm_retry_backoff_s=0.0
        ),
    )
    monkeypatch.setattr(llm_client.httpx, "post", _fake_post)
    monkeypatch.setattr(llm_client.time, "sleep", lambda s: None)
    return calls


def test_429_retried_then_succeeds(monkeypatch):
    """429 是瞬时错误：重试一次就能成功，用户不该看到错误。"""
    calls = _patch_sequence(monkeypatch, [_RateLimited(), _Resp(GOOD)])
    payload, _ = llm_client.ask("测试问句", schema=SCHEMA)
    assert payload["success"] is True
    assert calls["n"] == 2, "429 之后应当重试"


def test_429_exhausted_says_rate_limited(monkeypatch):
    """重试耗尽后，detail 必须说清是限流，而不是「模型没按要求返回结构」。"""
    calls = _patch_sequence(monkeypatch, [_RateLimited()])
    with pytest.raises(llm_client.ModelOutputInvalid) as exc:
        llm_client.ask("测试问句", schema=SCHEMA)
    msg = str(exc.value)
    assert "429" in msg or "限流" in msg or "繁忙" in msg
    assert "Client error" not in msg, "不该把 httpx 原始英文抛给用户"
    assert calls["n"] == 4, "首次 + 3 次重试"


def test_5xx_retried(monkeypatch):
    """5xx 也是瞬时错误，同样重试。"""

    class _Bad:
        def raise_for_status(self):
            raise llm_client.httpx.HTTPStatusError(
                "Server error '502 Bad Gateway'",
                request=llm_client.httpx.Request("POST", "https://example/x"),
                response=llm_client.httpx.Response(502),
            )

        def json(self):
            return {}

    calls = _patch_sequence(monkeypatch, [_Bad(), _Resp(GOOD)])
    payload, _ = llm_client.ask("测试问句", schema=SCHEMA)
    assert payload["success"] is True
    assert calls["n"] == 2


def test_4xx_other_not_retried(monkeypatch):
    """401/400 这类确定性错误不该重试——重试也不会好。"""

    class _Auth:
        def raise_for_status(self):
            raise llm_client.httpx.HTTPStatusError(
                "Client error '401 Unauthorized'",
                request=llm_client.httpx.Request("POST", "https://example/x"),
                response=llm_client.httpx.Response(401),
            )

        def json(self):
            return {}

    calls = _patch_sequence(monkeypatch, [_Auth(), _Resp(GOOD)])
    with pytest.raises(llm_client.ModelOutputInvalid):
        llm_client.ask("测试问句", schema=SCHEMA)
    assert calls["n"] == 1, "401 不该重试"
