"""Health and runtime information."""

from __future__ import annotations

import src
from src.api.deps import get_services
from fastapi import APIRouter

router = APIRouter(tags=["system"])


@router.get("/health")
def health() -> dict:
    services = get_services()
    return {
        "status": "ok",
        "version": src.__version__,
        "database": str(services.db.path),
        "analyses": services.repo.count(),
    }


@router.get("/system/info")
def system_info() -> dict:
    services = get_services()
    settings = services.settings
    return {
        "version": src.__version__,
        "watchlist": settings.watchlist,
        "model": getattr(services.pipeline.backend, "label", services.pipeline.backend.name),
        "llm_enabled": bool(settings.llm_enabled),
        "news_source": services.pipeline.news_service.source,
        "notify_channels": services.notifier.active,
        "database": str(services.db.path),
        "providers": [provider.name for provider in services.chain.providers],
    }
