"""应用配置：唯一来源是 .env（见 AGENTS.md §8）。"""

from __future__ import annotations

import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()


def _env(key: str, default: str = "") -> str:
    return os.environ.get(key, default)


@dataclass(frozen=True)
class Settings:
    # 数据库（应用一律用 reader，见 AGENTS.md R-3）
    dsn_host: str = _env("DSN_HOST", "127.0.0.1")
    dsn_port: int = int(_env("DSN_PORT", "3307"))
    dsn_user: str = _env("DSN_USER", "reader")
    dsn_password: str = _env("DSN_PASSWORD", "reader_pwd")
    db_name: str = _env("MYSQL_DATABASE", "askdata")

    # 模型
    base_url: str = _env("OPENAI_BASE_URL")
    api_key: str = _env("OPENAI_API_KEY")
    model: str = _env("OPENAI_MODEL")
    stub_mode: bool = _env("STUB_MODE", "1") == "1"

    # 行为参数
    row_limit: int = int(_env("ROW_LIMIT", "1000"))
    max_self_retry: int = int(_env("MAX_SELF_RETRY", "1"))
    exec_timeout_ms: int = int(_env("EXEC_TIMEOUT_MS", "10000"))
    llm_timeout_s: float = float(_env("LLM_TIMEOUT_S", "40"))

    # 模型网关的瞬时错误重试（429 限流 / 5xx）。
    # 不是「自修复」——自修复是 SQL 执行失败后带着错误回灌模型，这里重发的是同一个请求。
    llm_retry_times: int = int(_env("LLM_RETRY_TIMES", "3"))
    llm_retry_backoff_s: float = float(_env("LLM_RETRY_BACKOFF_S", "0.6"))


settings = Settings()
