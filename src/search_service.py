"""News search with Tavily support and a labelled offline demo feed."""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import random
import urllib.request

from config import Settings
from src.models import NewsItem, SymbolInfo

POSITIVE = {"beat", "growth", "record", "upgrade", "surge", "buyback", "profit", "strong", "wins", "approval", "demand"}
NEGATIVE = {"miss", "fall", "downgrade", "lawsuit", "probe", "loss", "weak", "cuts", "risk", "delay", "recall"}

TEMPLATES = {
    "positive": [
        "{name} posts stronger-than-expected quarterly revenue",
        "Analysts upgrade {name} on improving demand",
        "{name} announces buyback after record cash flow",
        "{name} wins new supply contract, shares gain",
    ],
    "neutral": [
        "{name} holds annual shareholder meeting",
        "{name} schedules earnings call for next week",
        "{name} keeps full-year outlook unchanged",
    ],
    "negative": [
        "{name} warns of margin pressure in core segment",
        "Regulator opens probe into {name} unit",
        "{name} cuts guidance after weak order book",
        "{name} faces supply delay, analysts trim targets",
    ],
}


def sentiment_score(texts: list[str]) -> float:
    """Keyword sentiment in the range -1..1 (0 = neutral)."""
    if not texts:
        return 0.0
    hits = 0
    for text in texts:
        words = set(text.lower().replace(",", " ").replace(".", " ").split())
        hits += len(words & POSITIVE) - len(words & NEGATIVE)
    return max(-1.0, min(1.0, hits / max(len(texts) * 2, 1)))


class NewsSearchService:
    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.api_key = settings.tavily_api_key
        self.source = "tavily" if self.api_key else "demo-wire"

    def search(self, info: SymbolInfo, limit: int = 5) -> list[NewsItem]:
        if self.api_key:
            try:
                return self._tavily(info, limit)
            except Exception:
                pass
        return self._demo(info, limit)

    def _tavily(self, info: SymbolInfo, limit: int) -> list[NewsItem]:
        payload = json.dumps(
            {
                "api_key": self.api_key,
                "query": f"{info.name} {info.symbol} stock news",
                "search_depth": "basic",
                "max_results": limit,
            }
        ).encode()
        request = urllib.request.Request(
            "https://api.tavily.com/search",
            data=payload,
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(request, timeout=15) as response:
            data = json.loads(response.read().decode())
        return [
            NewsItem(
                title=item.get("title", ""),
                source="tavily",
                published_at=item.get("published_date", "") or dt.date.today().isoformat(),
                url=item.get("url", ""),
                summary=(item.get("content", "") or "")[:280],
            )
            for item in data.get("results", [])[:limit]
        ]

    def _demo(self, info: SymbolInfo, limit: int) -> list[NewsItem]:
        seed = int(hashlib.sha256(f"{info.symbol}:{dt.date.today()}".encode()).hexdigest()[:10], 16)
        rnd = random.Random(seed)
        items: list[NewsItem] = []
        tones = ["positive", "neutral", "negative"]
        for index in range(limit):
            tone = rnd.choice(tones)
            title = rnd.choice(TEMPLATES[tone]).format(name=info.name)
            items.append(
                NewsItem(
                    title=title,
                    source="demo-wire",
                    published_at=(dt.date.today() - dt.timedelta(days=index)).isoformat(),
                    summary="Generated example headline. Set TAVILY_API_KEY for live news.",
                )
            )
        return items
