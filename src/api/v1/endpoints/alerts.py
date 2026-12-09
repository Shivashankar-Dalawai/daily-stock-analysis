"""Alert endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.deps import get_services

router = APIRouter(prefix="/alerts", tags=["alerts"])


class AlertIn(BaseModel):
    symbol: str = Field(min_length=1, max_length=20)
    metric: str = "price"
    operator: str = ">"
    threshold: float
    note: str = ""


@router.get("")
def list_alerts() -> dict:
    items = get_services().alerts.list_alerts()
    return {"count": len(items), "alerts": items}


@router.post("")
def create_alert(payload: AlertIn) -> dict:
    try:
        return get_services().alerts.create(
            payload.symbol, payload.metric, payload.operator, payload.threshold, payload.note
        )
    except Exception as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/evaluate")
def evaluate_alerts() -> dict:
    return get_services().alerts.evaluate()


@router.delete("/{alert_id}")
def delete_alert(alert_id: int) -> dict:
    if not get_services().alerts.delete(alert_id):
        raise HTTPException(status_code=404, detail="Alert not found")
    return {"deleted": alert_id}
