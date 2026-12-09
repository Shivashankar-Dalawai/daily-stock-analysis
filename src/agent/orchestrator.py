"""Agent orchestrator: answer strategy questions with live analysis context."""

from __future__ import annotations

from data_provider.base import ProviderChain, resolve_symbol
from src.agent.strategies import STRATEGIES, strategy_view, technical_score, classify
from src.core.pipeline import AnalysisPipeline
from src.models import Indicators


class AgentOrchestrator:
    def __init__(self, pipeline: AnalysisPipeline, chain: ProviderChain) -> None:
        self.pipeline = pipeline
        self.chain = chain

    @staticmethod
    def list_strategies() -> list[dict]:
        return [{"name": name, "description": text} for name, text in STRATEGIES.items()]

    def ask(self, question: str, symbol: str | None = None, strategy: str | None = None) -> dict:
        if not symbol:
            return {
                "answer": (
                    "Give a ticker and a strategy. Built-in strategies: "
                    + ", ".join(STRATEGIES)
                    + ". Example: symbol AAPL, strategy ma_cross."
                ),
                "strategy": None,
                "report": None,
            }
        strategy = strategy or "ma_cross"
        if strategy not in STRATEGIES:
            raise KeyError(strategy)

        report = self.pipeline.analyse(symbol)
        indicators = Indicators(**report.indicators)
        view = strategy_view(strategy, indicators, report.price)
        answer = (
            f"{report.name} ({report.symbol}): {view['signal'].upper()} on {strategy}. {view['reason']} "
            f"The analyst score is {report.score}/100 ({report.action}), trend {indicators.trend}, "
            f"RSI {indicators.rsi14:.1f}. Entry zone {report.levels['buy_low']:.2f}-{report.levels['buy_high']:.2f}, "
            f"stop {report.levels['stop_loss']:.2f}, target {report.levels['target']:.2f}. "
            f"Question was: {question.strip() or 'n/a'}"
        )
        return {"answer": answer, "strategy": view, "report": report.to_dict()}

    def quick_signal(self, symbol: str) -> dict:
        info = resolve_symbol(symbol)
        bars = self.chain.get_bars(info)
        from src.indicators import snapshot

        indicators = snapshot(bars)
        score = technical_score(indicators)
        action, stance = classify(score)
        return {
            "symbol": info.symbol,
            "name": info.name,
            "score": score,
            "action": action,
            "stance": stance,
            "trend": indicators.trend,
        }
