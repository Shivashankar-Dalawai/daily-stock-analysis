"""Decision signals derived from the latest stored analyses."""

from __future__ import annotations

from src.agent.strategies import classify, technical_score
from src.core.pipeline import AnalysisPipeline
from src.models import utc_now
from src.repositories.analysis_repo import AnalysisRepository


class DecisionSignalService:
    def __init__(self, repo: AnalysisRepository, pipeline: AnalysisPipeline | None = None) -> None:
        self.repo = repo
        self.pipeline = pipeline

    def build(self, watchlist: list[str] | None = None, max_age_reports: int = 100) -> dict:
        reports = self.repo.latest_per_symbol(limit=max_age_reports)
        signals = []
        for report in reports:
            indicators = report.get("indicators", {})
            confidence = min(100, abs(int(report["score"]) - 50) * 2)
            signals.append(
                {
                    "symbol": report["symbol"],
                    "name": report["name"],
                    "market": report["market"],
                    "action": report["action"],
                    "stance": report["stance"],
                    "score": report["score"],
                    "confidence": confidence,
                    "trend": indicators.get("trend", "unknown"),
                    "price": report.get("price"),
                    "created_at": report.get("created_at"),
                    "source": "analysis",
                }
            )

        if not signals and self.pipeline and watchlist:
            for symbol in watchlist:
                try:
                    report = self.pipeline.analyse(symbol, use_news=False)
                except Exception:
                    continue
                signals.append(
                    {
                        "symbol": report.symbol,
                        "name": report.name,
                        "market": report.market,
                        "action": report.action,
                        "stance": report.stance,
                        "score": report.score,
                        "confidence": min(100, abs(report.score - 50) * 2),
                        "trend": report.indicators["trend"],
                        "price": report.price,
                        "created_at": report.created_at,
                        "source": "quick",
                    }
                )

        counts = {key: sum(1 for item in signals if item["action"] == key) for key in ("buy", "hold", "sell")}
        return {"generated_at": utc_now(), "counts": counts, "signals": signals}
