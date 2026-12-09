"""Portfolio endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.deps import get_services

router = APIRouter(prefix="/portfolio", tags=["portfolio"])


class HoldingIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    quantity: float = Field(gt=0)
    avg_cost: float = Field(gt=0)


@router.get("")
def list_portfolio() -> dict:
    return get_services().portfolio.list_positions()


@router.post("")
def add_holding(payload: HoldingIn) -> dict:
    try:
        return get_services().portfolio.add(payload.symbol, payload.quantity, payload.avg_cost)
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{holding_id}")
def delete_holding(holding_id: int) -> dict:
    if not get_services().portfolio.remove(holding_id):
        raise HTTPException(status_code=404, detail="Holding not found")
    return {"deleted": holding_id}
