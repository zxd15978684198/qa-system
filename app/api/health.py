"""`GET /api/health`：三键（技术文档 C1，PRD AC-0）。

`demo_data` 是真检测，不是常量：init.sql 的 `search_log` 按导入时刻生成 40 个源日期，
日期点个数随「导入距今几天」衰减——今天导入是 7 个点，第 3 天起不足 5 个，
「最近 7 天」类问题就会静默变短。所以这里直接数日期点，低于 5 个就报 false。
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request

from app.config import settings
from app.core.schema_provider import connect

log = logging.getLogger(__name__)
router = APIRouter()

# 「最近 7 天」类问题至少要能覆盖 5 个日期点，否则演示会静默缺天数。
MIN_DEMO_DAYS = 5


def _demo_data_ok(cur) -> bool:
    """数 `search_log` 里有数据的日期点，够不够撑起「最近 7 天」。"""
    cur.execute("SELECT COUNT(DISTINCT DATE(search_time)) FROM search_log")
    row = cur.fetchone()
    return bool(row and row[0] is not None and row[0] >= MIN_DEMO_DAYS)


@router.get("/api/health")
def health(request: Request) -> dict:
    db_ok = False
    demo_ok = False
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            db_ok = cur.fetchone() is not None
            if db_ok:
                demo_ok = _demo_data_ok(cur)
    except Exception as exc:  # noqa: BLE001 - 健康检查不抛错，只报状态
        log.warning("health: 数据库不可用 %s", exc)

    model_ok = settings.stub_mode or bool(settings.api_key)

    return {
        "db": db_ok,
        "model": model_ok,
        "demo_data": demo_ok,
    }
