"""Short-lived cache for quote lookups used by portfolio and alerts."""

from __future__ import annotations

import time

from data_provider.base import ProviderChain, resolve_symbol
from src.models import Quote

CACHE_SECONDS = 30
_cache: dict[str, tuple[float, Quote]] = {}


def cached_quote(chain: ProviderChain, symbol: str) -> Quote:
    key = symbol.strip().upper()
    now = time.time()
    hit = _cache.get(key)
    if hit and now - hit[0] < CACHE_SECONDS:
        return hit[1]
    quote = chain.get_quote(resolve_symbol(symbol))
    _cache[key] = (now, quote)
    return quote


def clear_cache() -> None:
    _cache.clear()
