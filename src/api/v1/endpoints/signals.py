"""Decision signal endpoint."""

from __future__ import annotations

from fastapi import APIRouter

from src.api.deps import get_services

router = APIRouter(prefix="/signals", tags=["signals"])


@router.get("")
def list_signals() -> dict:
    services = get_services()
    return services.signals.build(watchlist=list(services.settings.watchlist))
