"""FastAPI application: JSON API plus the static web workspace."""

from __future__ import annotations

import pathlib

from fastapi import FastAPI
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from src import __version__
from src.api.v1.endpoints import agent, alerts, analysis, backtest, market, portfolio, screening, signals, system

WEB_DIR = pathlib.Path(__file__).resolve().parent.parent.parent / "web"


def create_app() -> FastAPI:
    app = FastAPI(
        title="Daily Stock Analysis API",
        version=__version__,
        description="Multi-market AI research clone: analysis pipeline, screening, portfolio, alerts, signals and backtests.",
    )
    for module in (system, analysis, market, portfolio, alerts, screening, signals, backtest, agent):
        app.include_router(module.router, prefix="/api/v1")

    @app.middleware("http")
    async def no_store_static(request, call_next):
        """Keep the local workspace assets fresh during development."""
        response = await call_next(request)
        if request.url.path in {"/", "/index.html", "/app.js", "/styles.css", "/architecture", "/architecture.html"}:
            response.headers["Cache-Control"] = "no-store"
        return response

    @app.get("/architecture", include_in_schema=False)
    def architecture() -> FileResponse:
        return FileResponse(WEB_DIR / "architecture.html")

    app.mount("/", StaticFiles(directory=str(WEB_DIR), html=True), name="web")
    return app


app = create_app()
