"""Provider protocol and symbol resolution for multi-market tickers."""

from __future__ import annotations

import abc
import logging

from src.models import Bar, Quote, SymbolInfo

log = logging.getLogger(__name__)

MARKET_BY_SUFFIX = {".T": ("JP", "JPY"), ".KS": ("KR", "KRW"), ".TW": ("TW", "TWD"), ".AX": ("AU", "AUD")}
CURRENCY = {"CN": "CNY", "HK": "HKD", "US": "USD", "JP": "JPY", "KR": "KRW", "TW": "TWD", "AU": "AUD"}
NAMES = {
    "600519": "Kweichow Moutai",
    "000001": "Ping An Bank",
    "300750": "CATL",
    "HK00700": "Tencent Holdings",
    "AAPL": "Apple Inc.",
    "MSFT": "Microsoft Corp.",
    "NVDA": "NVIDIA Corp.",
    "TSLA": "Tesla Inc.",
    "7203.T": "Toyota Motor",
    "005930.KS": "Samsung Electronics",
    "2330.TW": "TSMC",
    "BHP.AX": "BHP Group",
}


def resolve_symbol(raw: str) -> SymbolInfo:
    """Map a user ticker such as 600519, hk00700, AAPL or 7203.T to a market."""
    text = (raw or "").strip().upper()
    if not text:
        raise ValueError("Empty stock symbol")
    market = "US"
    if text.startswith("HK") and text[2:].isdigit():
        symbol = text
        market = "HK"
    elif text.isdigit() and len(text) == 6:
        symbol = text
        market = "CN"
    else:
        symbol = text
        for suffix, (suffix_market, _) in MARKET_BY_SUFFIX.items():
            if text.endswith(suffix):
                market = suffix_market
                break
    name = NAMES.get(symbol, f"{symbol} (demo profile)")
    return SymbolInfo(symbol=symbol, market=market, currency=CURRENCY.get(market, "USD"), name=name)


class MarketDataProvider(abc.ABC):
    name = "base"
    live = False

    @abc.abstractmethod
    def supports(self, info: SymbolInfo) -> bool: ...

    @abc.abstractmethod
    def get_bars(self, info: SymbolInfo, days: int = 180) -> list[Bar]: ...

    def get_quote(self, info: SymbolInfo) -> Quote:
        bars = self.get_bars(info, days=30)
        if len(bars) < 2:
            raise RuntimeError(f"{self.name}: no bars for {info.symbol}")
        last, prev = bars[-1], bars[-2]
        change = (last.close - prev.close) / prev.close * 100 if prev.close else 0.0
        return Quote(
            symbol=info.symbol,
            name=info.name,
            market=info.market,
            price=last.close,
            prev_close=prev.close,
            change_pct=round(change, 2),
            currency=info.currency,
            volume=last.volume,
            source=self.name,
        )


class ProviderChain:
    """Try each provider in order and fall back on error or unsupported market."""

    def __init__(self, providers: list[MarketDataProvider]) -> None:
        self.providers = providers
        self.last_source = ""

    def _pick(self, info: SymbolInfo):
        for provider in self.providers:
            if provider.supports(info):
                try:
                    yield provider
                except Exception as exc:  # pragma: no cover - defensive
                    log.warning("provider %s failed for %s: %s", provider.name, info.symbol, exc)

    def get_bars(self, info: SymbolInfo, days: int = 180) -> list[Bar]:
        for provider in self.providers:
            if not provider.supports(info):
                continue
            try:
                bars = provider.get_bars(info, days=days)
                if bars:
                    self.last_source = provider.name
                    return bars
            except Exception as exc:
                log.warning("provider %s failed for %s: %s", provider.name, info.symbol, exc)
        raise RuntimeError(f"No provider returned bars for {info.symbol}")

    def get_quote(self, info: SymbolInfo) -> Quote:
        for provider in self.providers:
            if not provider.supports(info):
                continue
            try:
                quote = provider.get_quote(info)
                self.last_source = provider.name
                return quote
            except Exception as exc:
                log.warning("provider %s failed for %s: %s", provider.name, info.symbol, exc)
        raise RuntimeError(f"No provider returned a quote for {info.symbol}")
