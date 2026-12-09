"""Optional key-less real quote source (Stooq daily CSV, US symbols only)."""

from __future__ import annotations

import csv
import io
import time
import urllib.request

from data_provider.base import MarketDataProvider
from src.models import Bar, SymbolInfo

CACHE_SECONDS = 120
_cache: dict[str, tuple[float, list[Bar]]] = {}


class StooqProvider(MarketDataProvider):
    name = "stooq"
    live = True

    def supports(self, info: SymbolInfo) -> bool:
        return info.market == "US" and info.symbol.isalpha()

    def get_bars(self, info: SymbolInfo, days: int = 180) -> list[Bar]:
        ticker = f"{info.symbol.lower()}.us"
        now = time.time()
        cached = _cache.get(ticker)
        if cached and now - cached[0] < CACHE_SECONDS:
            return cached[1][-days:]

        url = f"https://stooq.com/q/d/l/?s={ticker}&i=d"
        request = urllib.request.Request(url, headers={"User-Agent": "dsa-clone/1.0"})
        with urllib.request.urlopen(request, timeout=8) as response:
            text = response.read().decode("utf-8", "replace")
        rows = list(csv.DictReader(io.StringIO(text)))
        if not rows or "Close" not in rows[0]:
            raise RuntimeError("stooq: unexpected CSV payload")
        bars = [
            Bar(
                date=row["Date"],
                open=float(row["Open"]),
                high=float(row["High"]),
                low=float(row["Low"]),
                close=float(row["Close"]),
                volume=int(float(row.get("Volume") or 0)),
            )
            for row in rows
            if row.get("Close")
        ]
        _cache[ticker] = (now, bars)
        return bars[-days:]
