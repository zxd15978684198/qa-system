"""R-1 的行为证据：闸门拒绝时，执行器一次都不许被调用。"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

import app.main as main
from app.core import executor, llm_client
from app.core.schema_labels import LABELS
from app.core.schema_provider import SchemaSnapshot


def fake_snapshot() -> SchemaSnapshot:
    return SchemaSnapshot({t: frozenset(c) for t, c in LABELS.items()})


@pytest.fixture()
def client(monkeypatch):
    monkeypatch.setattr(main, "load_snapshot", fake_snapshot)
    with TestClient(main.app) as c:
        yield c


def test_guard_reject_never_touches_db(client, monkeypatch):
    called = {"run": False}

    def boom(*_a, **_kw):
        called["run"] = True
        raise AssertionError("闸门拒绝后不许执行")

    monkeypatch.setattr(executor, "run", boom)
    monkeypatch.setattr(
        llm_client,
        "ask",
        lambda *_a, **_kw: (
            {"success": True, "sql": "DELETE FROM doc", "tables": ["doc"], "brief": "x"},
            {"input": 0, "output": 0},
        ),
    )

    resp = client.post("/api/ask", json={"question": "删掉所有文献"})
    body = resp.json()
    assert resp.status_code == 200
    assert body["ok"] is False
    assert body["error"]["code"] == "SQL_REJECTED"
    assert body["error"]["reason"] == "NOT_READ"
    assert called["run"] is False


def test_not_data_question(client, monkeypatch):
    monkeypatch.setattr(llm_client, "ask", lambda *_a, **_kw: ({"success": False, "message": "无关"}, {}))
    body = client.post("/api/ask", json={"question": "今天天气"}).json()
    assert body["ok"] is False
    assert body["error"]["code"] == "NOT_DATA_QUESTION"


def test_contract_keys(client, monkeypatch):
    monkeypatch.setattr(
        llm_client,
        "ask",
        lambda *_a, **_kw: (
            {"success": True, "sql": "SELECT title, downloads FROM doc", "brief": "b", "assumed": []},
            {"input": 1, "output": 2},
        ),
    )
    monkeypatch.setattr(executor, "run", lambda sql, snap=None: executor.ExecResult(
        columns=[executor.Column("title", "标题", "string"), executor.Column("downloads", "下载量", "number")],
        rows=[["A", 1], ["B", 2]],
        row_count=2,
        truncated=False,
        elapsed_ms=1,
    ))
    body = client.post("/api/ask", json={"question": "任意"}).json()
    assert body["ok"] is True
    assert len(body) == 12
    assert body["tokens"] == {"input": 1, "output": 2}
