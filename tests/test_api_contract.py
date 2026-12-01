"""C1 接口契约：成功 12 键、失败键集合、HTTP 200（技术文档 §4.1）。

不连库、不联网：monkeypatch `llm_client.ask` 与 `executor.run`。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core import executor, llm_client
from app.core.executor import Column, ExecResult
from app.main import app

SUCCESS_KEYS = {
    "ok", "sql", "columns", "rows", "row_count", "truncated",
    "chart", "brief", "assumed", "elapsed_ms", "tokens", "retried",
}
ERROR_KEYS = {"ok", "error", "elapsed_ms", "retried"}
ERROR_INNER_KEYS = {"code", "reason", "message", "detail"}


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _fake_result() -> ExecResult:
    return ExecResult(
        columns=[
            Column(name="title", label="标题", type="string"),
            Column(name="downloads", label="下载量", type="number"),
        ],
        rows=[["中文问答系统的检索增强方法", 3300]],
        row_count=1,
        truncated=False,
        elapsed_ms=12,
    )


def test_success_has_exactly_12_keys(client, monkeypatch):
    monkeypatch.setattr(
        llm_client,
        "ask",
        lambda *a, **k: (
            {"success": True, "sql": "SELECT title, downloads FROM doc", "brief": "b", "assumed": []},
            {"input": 1, "output": 2},
        ),
    )
    monkeypatch.setattr(executor, "run", lambda *a, **k: _fake_result())

    resp = client.post("/api/ask", json={"question": "2024 年下载量前 10 的文献"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == SUCCESS_KEYS
    assert body["ok"] is True
    assert set(body["chart"]) == {"type", "x", "y"}
    assert set(body["tokens"]) == {"input", "output"}


def test_sql_rejected_shape(client, monkeypatch):
    monkeypatch.setattr(
        llm_client,
        "ask",
        lambda *a, **k: ({"success": True, "sql": "DELETE FROM doc", "brief": "b"}, {"input": 1, "output": 2}),
    )
    resp = client.post("/api/ask", json={"question": "删除所有文献"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == ERROR_KEYS
    assert body["ok"] is False
    assert set(body["error"]) == ERROR_INNER_KEYS
    assert body["error"]["code"] == "SQL_REJECTED"


def test_model_output_invalid_shape(client, monkeypatch):
    def boom(*a, **k):
        raise llm_client.ModelOutputInvalid("输出里没有 JSON 对象")

    monkeypatch.setattr(llm_client, "ask", boom)
    resp = client.post("/api/ask", json={"question": "随便问问"})
    assert resp.status_code == 200
    body = resp.json()
    assert set(body) == ERROR_KEYS
    assert body["error"]["code"] == "MODEL_OUTPUT_INVALID"


def test_not_data_question_shape(client, monkeypatch):
    monkeypatch.setattr(
        llm_client,
        "ask",
        lambda *a, **k: ({"success": False, "message": "这不是数据问题"}, {"input": 1, "output": 2}),
    )
    resp = client.post("/api/ask", json={"question": "今天天气"})
    body = resp.json()
    assert body["ok"] is False
    assert body["error"]["code"] == "NOT_DATA_QUESTION"


def test_empty_question_is_422(client):
    """请求体非法走 FastAPI 的 422，不属于契约里的 5 个错误码。"""
    resp = client.post("/api/ask", json={"question": ""})
    assert resp.status_code == 422


def test_health_has_three_keys(client):
    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert set(resp.json()) == {"db", "model", "demo_data"}
