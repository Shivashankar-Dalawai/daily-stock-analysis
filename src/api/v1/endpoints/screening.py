"""Screening endpoints."""

from __future__ import annotations

from fastapi import APIRouter
from pydantic import BaseModel, Field

from src.api.deps import get_services
from src.services.screening_service import UNIVERSE

router = APIRouter(prefix="/screening", tags=["screening"])


class ScreenRequest(BaseModel):
    markets: list[str] | None = None
    min_score: int = Field(default=0, ge=0, le=100)
    max_score: int = Field(default=100, ge=0, le=100)
    trend: str | None = None
    rsi_max: float = Field(default=100.0, ge=0, le=100)


@router.get("/universe")
def universe() -> dict:
    return {"symbols": UNIVERSE}


@router.post("/run")
def run_screen(payload: ScreenRequest) -> dict:
    return get_services().screening.run(
        markets=payload.markets,
        min_score=payload.min_score,
        max_score=payload.max_score,
        trend=payload.trend,
        rsi_max=payload.rsi_max,
    )
