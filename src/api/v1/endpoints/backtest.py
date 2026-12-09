"""Backtest endpoint."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.deps import get_services

router = APIRouter(prefix="/backtest", tags=["backtest"])


class BacktestRequest(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    fast: int = Field(default=10, ge=2, le=120)
    slow: int = Field(default=30, ge=3, le=250)
    capital: float = Field(default=100_000.0, gt=0)
    days: int = Field(default=365, ge=90, le=1500)


@router.post("/run")
def run_backtest(payload: BacktestRequest) -> dict:
    try:
        return get_services().backtest.run(
            payload.symbol,
            fast=payload.fast,
            slow=payload.slow,
            capital=payload.capital,
            days=payload.days,
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
