"""Service registry: one wired object graph shared by API and CLI."""

from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache

from config import settings as app_settings
from data_provider.base import ProviderChain
from data_provider.demo import DemoProvider
from data_provider.stooq import StooqProvider
from src.agent.orchestrator import AgentOrchestrator
from src.core.market_review import MarketReviewService
from src.core.pipeline import AnalysisPipeline
from src.llm import build_backend
from src.notification import NotificationRouter
from src.repositories.analysis_repo import AnalysisRepository
from src.search_service import NewsSearchService
from src.services.alert_service import AlertService
from src.services.backtest_service import BacktestService
from src.services.decision_signal_service import DecisionSignalService
from src.services.portfolio_service import PortfolioService
from src.services.screening_service import ScreeningService
from src.storage import Database


@dataclass
class Services:
    settings: object
    db: Database
    repo: AnalysisRepository
    chain: ProviderChain
    pipeline: AnalysisPipeline
    market_review: MarketReviewService
    notifier: NotificationRouter
    portfolio: PortfolioService
    alerts: AlertService
    screening: ScreeningService
    signals: DecisionSignalService
    backtest: BacktestService
    agent: AgentOrchestrator


@lru_cache(maxsize=1)
def get_services() -> Services:
    settings = app_settings
    db = Database(settings.database_path)
    repo = AnalysisRepository(db)

    providers = []
    if settings.use_stooq:
        providers.append(StooqProvider())
    providers.append(DemoProvider())
    chain = ProviderChain(providers)

    news = NewsSearchService(settings)
    backend = build_backend(settings)
    pipeline = AnalysisPipeline(settings, chain, news, backend, repo)
    notifier = NotificationRouter(settings)
    market_review = MarketReviewService(chain)

    return Services(
        settings=settings,
        db=db,
        repo=repo,
        chain=chain,
        pipeline=pipeline,
        market_review=market_review,
        notifier=notifier,
        portfolio=PortfolioService(db, chain),
        alerts=AlertService(db, chain),
        screening=ScreeningService(chain),
        signals=DecisionSignalService(repo, pipeline),
        backtest=BacktestService(chain),
        agent=AgentOrchestrator(pipeline, chain),
    )
