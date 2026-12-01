"""`GET /api/health`：三键（技术文档 C1，PRD AC-0）。"""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request

from app.config import settings
from app.core.schema_provider import connect

log = logging.getLogger(__name__)
router = APIRouter()


@router.get("/api/health")
def health(request: Request) -> dict:
    db_ok = False
    try:
        with connect() as conn, conn.cursor() as cur:
            cur.execute("SELECT 1")
            db_ok = cur.fetchone() is not None
    except Exception as exc:  # noqa: BLE001 - 健康检查不抛错，只报状态
        log.warning("health: 数据库不可用 %s", exc)

    model_ok = settings.stub_mode or bool(settings.api_key)

    return {
        "db": db_ok,
        "model": model_ok,
        # 演示数据来自 init.sql 的种子，不是本系统生成的；这一项恒为 false
        "demo_data": False,
    }
