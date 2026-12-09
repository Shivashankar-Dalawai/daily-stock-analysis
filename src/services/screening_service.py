"""Stock screening across a small multi-market universe."""

from __future__ import annotations

from data_provider.base import ProviderChain, resolve_symbol
from src.agent.strategies import classify, technical_score
from src.indicators import snapshot

UNIVERSE = [
    "600519",
    "000001",
    "300750",
    "hk00700",
    "AAPL",
    "MSFT",
    "NVDA",
    "TSLA",
    "7203.T",
    "005930.KS",
    "2330.TW",
    "BHP.AX",
]


class ScreeningService:
    def __init__(self, chain: ProviderChain) -> None:
        self.chain = chain

    def run(
        self,
        markets: list[str] | None = None,
        min_score: int = 0,
        max_score: int = 100,
        trend: str | None = None,
        rsi_max: float = 100.0,
    ) -> dict:
        rows = []
        errors = 0
        for raw in UNIVERSE:
            info = resolve_symbol(raw)
            if markets and info.market not in markets:
                continue
            try:
                bars = self.chain.get_bars(info, days=180)
                quote = self.chain.get_quote(info)
                indicators = snapshot(bars)
            except Exception:
                errors += 1
                continue
            score = technical_score(indicators)
            action, stance = classify(score)
            if not (min_score <= score <= max_score):
                continue
            if trend and indicators.trend != trend:
                continue
            if indicators.rsi14 > rsi_max:
                continue
            rows.append(
                {
                    "symbol": info.symbol,
                    "name": info.name,
                    "market": info.market,
                    "price": quote.price,
                    "change_pct": quote.change_pct,
                    "score": score,
                    "action": action,
                    "stance": stance,
                    "trend": indicators.trend,
                    "rsi14": indicators.rsi14,
                    "momentum_20d": indicators.momentum_20d,
                }
            )
        rows.sort(key=lambda item: item["score"], reverse=True)
        return {"count": len(rows), "rows": rows, "errors": errors, "universe": len(UNIVERSE)}
