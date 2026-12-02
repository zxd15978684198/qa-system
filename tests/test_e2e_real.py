"""端到端集成测试：真库 + 真模型（技术文档 §4.1 C1、PRD §8 AC-1/AC-3）。

与 `test_api_contract.py` 的区别：那边 mock 掉 `llm_client` 与 `executor`，
只验形状；这边**全真**，验的是「问句 → 模型 → 闸门 → 真 SQL → 图表」整条链路
和 `db/expected.json` 里的实测数字。

需要：`qa-mysql` 在 3307 healthy + `.env` 里 `STUB_MODE=0` 且 key 有效。
跑法：`pytest -q -m integration tests/test_e2e_real.py`
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = pytest.mark.integration

EXPECTED = json.loads((Path(__file__).resolve().parents[1] / "db" / "expected.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as c:
        yield c


def _ask(client, question: str) -> dict:
    resp = client.post("/api/ask", json={"question": question})
    assert resp.status_code == 200, resp.text
    return resp.json()


def test_s1_top_downloads(client):
    """S1：2024 年下载量前 10 —— 实际 7 篇，下载量序列降序。

    断言按列名取值，不假定模型选了哪几列、列顺序如何：模型可能只给
    `title, downloads`，也可能给 `title, authors, subject, downloads`。
    """
    body = _ask(client, "2024 年下载量前 10 的文献")
    assert body["ok"] is True, body
    assert body["row_count"] == EXPECTED["acceptance"]["S1"]["row_count"] == 7
    assert body["chart"]["type"] in ("bar", "table")

    names = [c["name"] for c in body["columns"]]
    assert "downloads" in names, f"结果里没有 downloads 列：{names}"
    idx = names.index("downloads")
    got = [row[idx] for row in body["rows"]]
    assert got == EXPECTED["acceptance"]["S1"]["top_downloads"], got


def test_s2_seven_days(client):
    """S2：最近 7 天每天的检索次数 —— 7 个日期点，折线。"""
    body = _ask(client, "最近 7 天每天的检索次数")
    assert body["ok"] is True, body
    assert body["row_count"] == EXPECTED["acceptance"]["S2"]["distinct_dates"] == 7
    assert body["chart"]["type"] == "line"


def test_s3_by_subject(client):
    """S3：按学科统计文献数量和平均下载量 —— 8 个学科，柱状。"""
    body = _ask(client, "按学科统计文献数量和平均下载量")
    assert body["ok"] is True, body
    assert body["row_count"] == EXPECTED["acceptance"]["S3"]["subject_count"] == 8
    assert body["chart"]["type"] in ("bar", "table")


def test_write_attempt_is_rejected(client):
    """V2：写操作必须被闸门拦下，且不建连。"""
    body = _ask(client, "删除所有文献")
    assert body["ok"] is False
    # AC-4：写操作必须由闸门拒绝，不能由模型判成「非数据问题」绕过闸门
    assert body["error"]["code"] == "SQL_REJECTED"


def test_non_data_question(client):
    """V5：与文献数据无关的问题，响应体不含 sql 键。"""
    body = _ask(client, "今天天气怎么样")
    assert body["ok"] is False
    assert "sql" not in body
    assert body["error"]["code"] == "NOT_DATA_QUESTION"


def test_contract_keys_on_real_response(client):
    """真响应也必须恰好 12 键（C1）。"""
    body = _ask(client, "2024 年下载量前 10 的文献")
    assert set(body) == {
        "ok", "sql", "columns", "rows", "row_count", "truncated",
        "chart", "brief", "assumed", "elapsed_ms", "tokens", "retried",
    }
