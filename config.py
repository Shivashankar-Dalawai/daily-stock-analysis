"""Environment-driven settings for the Daily Stock Analysis clone."""

from __future__ import annotations

import os
import pathlib

BASE_DIR = pathlib.Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"


def load_env(path: pathlib.Path | None = None) -> None:
    """Minimal .env loader (no external dependency)."""
    env_path = path or BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _bool(name: str, default: bool = False) -> bool:
    raw = os.getenv(name)
    if raw is None:
        return default
    return raw.strip().lower() in {"1", "true", "yes", "on"}


class Settings:
    def __init__(self) -> None:
        load_env()
        self.database_path = os.getenv("DSA_DATABASE_PATH", str(DATA_DIR / "dsa.db"))
        self.host = os.getenv("DSA_HOST", "127.0.0.1")
        self.port = int(os.getenv("DSA_PORT", "8000"))
        self.watchlist = [
            item.strip()
            for item in os.getenv("STOCK_LIST", "600519,hk00700,AAPL").split(",")
            if item.strip()
        ]
        self.run_at = os.getenv("DSA_RUN_AT", "18:00")
        self.notify = _bool("DSA_NOTIFY", False)

        self.openai_api_key = os.getenv("OPENAI_API_KEY", "").strip()
        self.openai_base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        self.openai_model = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
        self.llm_timeout = int(os.getenv("DSA_LLM_TIMEOUT", "45"))

        self.tavily_api_key = os.getenv("TAVILY_API_KEY", "").strip()
        self.use_stooq = _bool("DSA_USE_STOOQ", False)

        self.telegram_bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
        self.telegram_chat_id = os.getenv("TELEGRAM_CHAT_ID", "").strip()
        self.webhook_url = os.getenv("WEBHOOK_URL", "").strip()

    @property
    def llm_enabled(self) -> bool:
        return bool(self.openai_api_key)


settings = Settings()
