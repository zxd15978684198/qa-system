"""`/api/health` 的 `demo_data` 是真检测，不是常量。

背景：init.sql 的 `search_log` 按导入时刻生成 40 个源日期，落在「今天及之前」的
日期点随天数衰减——今天导入 7 个点，第 3 天起不足 5 个。健康检查若把它写成常量，
演示前就看不出数据已经过期。这里连真库（R-9：涉及真实库的断言必须连真库）。

需要：`qa-mysql` 在 3307 healthy + `.env` 里 `STUB_MODE=0` 且 key 有效。
"""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.core.schema_provider import connect
from app.main import app

pytestmark = pytest.mark.integration


@pytest.fixture()
def client():
    with TestClient(app) as c:
        yield c


def _distinct_days() -> int:
    with connect() as conn, conn.cursor() as cur:
        cur.execute("SELECT COUNT(DISTINCT DATE(search_time)) FROM search_log")
        return cur.fetchone()[0]


def test_demo_data_true_when_enough_days(client):
    """刚导入的库日期点够 5 个，`demo_data` 必须为 true。"""
    days = _distinct_days()
    if days < 5:
        pytest.skip(f"当前库只有 {days} 个日期点，已过期，先 docker compose down -v && up -d")

    resp = client.get("/api/health")
    assert resp.status_code == 200
    assert resp.json()["demo_data"] is True


def test_demo_data_matches_real_day_count(client):
    """返回的 demo_data 必须与真库日期点数一致，不能是写死的常量。"""
    days = _distinct_days()
    resp = client.get("/api/health")
    assert resp.json()["demo_data"] is (days >= 5)
