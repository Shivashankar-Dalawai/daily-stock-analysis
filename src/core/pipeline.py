"""Analysis pipeline: fetch data, compute indicators, search news, analyse, save."""

from __future__ import annotations

import datetime as dt
import logging

from config import Settings
from data_provider.base import ProviderChain, resolve_symbol
from src.indicators import snapshot
from src.models import AnalysisReport, RunResult, utc_now
from src.repositories.analysis_repo import AnalysisRepository
from src.search_service import NewsSearchService

log = logging.getLogger(__name__)


class AnalysisPipeline:
    def __init__(
        self,
        settings: Settings,
        chain: ProviderChain,
        news_service: NewsSearchService,
        backend,
        repo: AnalysisRepository,
    ) -> None:
        self.settings = settings
        self.chain = chain
        self.news_service = news_service
        self.backend = backend
        self.repo = repo

    def analyse(self, raw_symbol: str, use_news: bool = True) -> AnalysisReport:
        info = resolve_symbol(raw_symbol)
        bars = self.chain.get_bars(info, days=180)
        if len(bars) < 30:
            raise ValueError(f"Not enough price data for {info.symbol}")
        quote = self.chain.get_quote(info)
        indicators = snapshot(bars)
        news = self.news_service.search(info) if use_news else []

        context = {"info": info, "quote": quote, "indicators": indicators, "news": news, "bars": bars}
        data = self.backend.analyse(context)

        return AnalysisReport(
            symbol=info.symbol,
            name=info.name,
            market=info.market,
            currency=info.currency,
            price=quote.price,
            change_pct=quote.change_pct,
            score=int(data["score"]),
            action=data["action"],
            stance=data["stance"],
            summary=data["summary"],
            risks=list(data["risks"]),
            catalysts=list(data["catalysts"]),
            checklist=list(data["checklist"]),
            levels={key: round(float(value), 2) for key, value in data["levels"].items()},
            indicators=indicators.to_dict(),
            news=[item.to_dict() for item in news],
            model=getattr(self.backend, "label", self.backend.name),
        )

    def run(self, symbols: list[str], use_news: bool = True, save: bool = True) -> RunResult:
        started = utc_now()
        reports: list[AnalysisReport] = []
        errors: list[str] = []
        for raw in symbols:
            try:
                report = self.analyse(raw, use_news=use_news)
                if save:
                    self.repo.save(report)
                reports.append(report)
            except Exception as exc:
                log.warning("analysis failed for %s: %s", raw, exc)
                errors.append(f"{raw}: {exc}")
        finished = utc_now()
        if errors:
            log.info("run finished with %d error(s): %s", len(errors), "; ".join(errors))
        return RunResult(
            started_at=started,
            finished_at=finished,
            reports=reports,
            notified=False,
            provider=self.chain.last_source or "demo",
            model=getattr(self.backend, "label", self.backend.name),
        )


def default_symbols(settings: Settings) -> list[str]:
    return settings.watchlist or [f"DEMO{dt.date.today():%m%d}"]
