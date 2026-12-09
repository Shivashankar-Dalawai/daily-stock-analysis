"""Deterministic offline market data so the project runs with zero keys."""

from __future__ import annotations

import datetime as dt
import hashlib
import math
import random
from functools import lru_cache

from data_provider.base import MarketDataProvider
from src.models import Bar, SymbolInfo


def _rng(key: str) -> random.Random:
    seed = int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:12], 16)
    return random.Random(seed)


class DemoProvider(MarketDataProvider):
    """Synthetic but stable OHLCV series derived from the ticker hash."""

    name = "demo"
    live = False

    def supports(self, info: SymbolInfo) -> bool:
        return True

    @lru_cache(maxsize=256)
    def _bars_cached(self, symbol: str, today: str) -> tuple[Bar, ...]:
        """Build one long fixed series per symbol, so every window ends on the same bar."""
        rnd = _rng(symbol)
        price = 25 + rnd.random() * 220
        drift = (rnd.random() - 0.42) * 0.0016
        vol = 0.009 + rnd.random() * 0.016
        base_volume = int(2_000_000 + rnd.random() * 30_000_000)
        end = dt.date.fromisoformat(today)
        bars: list[Bar] = []
        index = 0
        for offset in range(900, 0, -1):
            day = end - dt.timedelta(days=offset)
            if day.weekday() >= 5:
                continue
            index += 1
            wave = math.sin(index / 11.0) * 0.0035
            price = max(1.0, price * (1 + drift + wave + rnd.gauss(0, vol)))
            span = abs(rnd.gauss(0, vol))
            high = price * (1 + span)
            low = price * (1 - span)
            open_price = low + (high - low) * rnd.random()
            volume = int(base_volume * (0.6 + rnd.random()))
            bars.append(
                Bar(
                    date=day.isoformat(),
                    open=round(open_price, 2),
                    high=round(high, 2),
                    low=round(low, 2),
                    close=round(price, 2),
                    volume=volume,
                )
            )
        return tuple(bars)

    def get_bars(self, info: SymbolInfo, days: int = 180) -> list[Bar]:
        today = dt.date.today().isoformat()
        bars = list(self._bars_cached(info.symbol, today))
        return bars[-max(days, 70):]
