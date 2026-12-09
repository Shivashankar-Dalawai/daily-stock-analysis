"""Analysis run and history endpoints."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from src.api.deps import get_services
from src.notification import build_dashboard_markdown

router = APIRouter(prefix="/analysis", tags=["analysis"])


class AnalysisRequest(BaseModel):
    symbols: list[str] = Field(default_factory=list)
    notify: bool = False
    use_news: bool = True


@router.post("/run")
def run_analysis(payload: AnalysisRequest) -> dict:
    services = get_services()
    symbols = payload.symbols or list(services.settings.watchlist)
    result = services.pipeline.run(symbols, use_news=payload.use_news)
    if not result.reports:
        raise HTTPException(status_code=502, detail="No report was generated for the given symbols")

    notification = None
    if payload.notify:
        dashboard = build_dashboard_markdown(result.reports)
        notification = services.notifier.send(dashboard)
        result.notified = bool(notification["delivered"])

    body = result.to_dict()
    body["notification"] = notification
    return body


@router.get("/history")
def history(limit: int = 30, symbol: str | None = None) -> dict:
    if limit < 1 or limit > 200:
        raise HTTPException(status_code=400, detail="limit must be between 1 and 200")
    reports = get_services().repo.list_reports(limit=limit, symbol=symbol)
    return {"count": len(reports), "reports": reports}


@router.get("/history/{report_id}")
def history_item(report_id: int) -> dict:
    report = get_services().repo.get(report_id)
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return report
