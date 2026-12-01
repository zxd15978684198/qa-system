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
