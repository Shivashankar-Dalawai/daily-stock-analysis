"""Market review and single quotes."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from data_provider.base import resolve_symbol
from src.api.deps import get_services

router = APIRouter(prefix="/market", tags=["market"])


@router.get("/review")
def review(force: bool = False) -> dict:
    return get_services().market_review.build(force=force)


@router.get("/quote/{symbol}")
def quote(symbol: str) -> dict:
    services = get_services()
    try:
        info = resolve_symbol(symbol)
        return services.chain.get_quote(info).to_dict()
    except Exception as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
