"""Strategy question endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.deps import get_services

router = APIRouter(prefix="/agent", tags=["agent"])


class AskRequest(BaseModel):
    question: str = Field(default="", max_length=1000)
    symbol: str | None = Field(default=None, max_length=20)
    strategy: str | None = None


@router.get("/strategies")
def strategies() -> dict:
    return {"strategies": get_services().agent.list_strategies()}


@router.post("/ask")
def ask(payload: AskRequest) -> dict:
    try:
        return get_services().agent.ask(payload.question, payload.symbol, payload.strategy)
    except KeyError as exc:
        raise HTTPException(status_code=400, detail=f"Unknown strategy: {exc}") from exc
    except Exception as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
