"""FastAPI 入口：启动期取一次 schema 快照（AGENTS.md R-2 的唯一例外）。"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import ask as ask_api
from app.api import health as health_api
from app.core import logging as asklog
from app.core.schema_provider import check_demo_window, load_snapshot

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
asklog.setup()
log = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.snapshot = load_snapshot()
    app.state.demo_window = check_demo_window()
    log.info("启动完成：%s 张表", len(app.state.snapshot.tables))
    yield
    app.state.snapshot = None


app = FastAPI(title="智能问数 MVP", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

app.include_router(health_api.router)
app.include_router(ask_api.router)
