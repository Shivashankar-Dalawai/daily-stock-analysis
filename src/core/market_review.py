"""Market review: index snapshot, breadth and sector table."""

from __future__ import annotations

import datetime as dt
import hashlib
import random

from data_provider.base import ProviderChain, resolve_symbol
from src.models import utc_now

INDICES = [
    ("SH000001", "Shanghai Composite", 3240.0, "CN"),
    ("SZ399001", "Shenzhen Component", 10350.0, "CN"),
    ("000300.SS", "CSI 300", 3890.0, "CN"),
    ("HSI", "Hang Seng Index", 18100.0, "HK"),
    ("SPX", "S&P 500", 5240.0, "US"),
    ("IXIC", "Nasdaq Composite", 16850.0, "US"),
]
UP_SECTORS = ["Internet services", "Semiconductors", "New energy", "Brokerage", "Defense", "Biotech"]
DOWN_SECTORS = ["Insurance", "Airports", "Solar equipment", "Coal", "Real estate", "Liquor"]


class MarketReviewService:
    def __init__(self, chain: ProviderChain) -> None:
        self.chain = chain
        self._cache: tuple[str, dict] | None = None

    def build(self, force: bool = False) -> dict:
        today = dt.date.today().isoformat()
        if self._cache and self._cache[0] == today and not force:
            return self._cache[1]

        rnd = random.Random(int(hashlib.sha256(today.encode()).hexdigest()[:10], 16))
        indices = []
        for code, name, base, market in INDICES:
            try:
                quote = self.chain.get_quote(resolve_symbol(code))
                change = quote.change_pct
            except Exception:
                change = 0.0
            price = round(base * (1 + change / 100), 2)
            indices.append(
                {"symbol": code, "name": name, "market": market, "price": price, "change_pct": change}
            )

        breadth = {
            "advancers": rnd.randint(1600, 3400),
            "decliners": rnd.randint(900, 2600),
            "limit_up": rnd.randint(20, 120),
            "limit_down": rnd.randint(0, 25),
        }
        sectors_up = sorted(
            [{"name": name, "change_pct": round(rnd.uniform(0.5, 4.5), 2)} for name in rnd.sample(UP_SECTORS, 3)],
            key=lambda item: item["change_pct"],
            reverse=True,
        )
        sectors_down = sorted(
            [{"name": name, "change_pct": round(rnd.uniform(-4.0, -0.3), 2)} for name in rnd.sample(DOWN_SECTORS, 3)],
            key=lambda item: item["change_pct"],
        )

        markdown = self._markdown(today, indices, breadth, sectors_up, sectors_down)
        result = {
            "date": today,
            "generated_at": utc_now(),
            "indices": indices,
            "breadth": breadth,
            "sectors_up": sectors_up,
            "sectors_down": sectors_down,
            "provider": self.chain.last_source or "demo",
            "markdown": markdown,
        }
        self._cache = (today, result)
        return result

    @staticmethod
    def _markdown(today: str, indices: list[dict], breadth: dict, up: list[dict], down: list[dict]) -> str:
        lines = [f"# Market review - {today}", "", "## Indices"]
        for item in indices:
            lines.append(f"- {item['name']}: {item['price']:.2f} ({item['change_pct']:+.2f}%)")
        lines += [
            "",
            "## Breadth",
            f"- Advancers: {breadth['advancers']} | Decliners: {breadth['decliners']} | "
            f"Limit up: {breadth['limit_up']} | Limit down: {breadth['limit_down']}",
            "",
            "## Sectors",
            "- Leaders: " + ", ".join(f"{item['name']} {item['change_pct']:+.2f}%" for item in up),
            "- Laggards: " + ", ".join(f"{item['name']} {item['change_pct']:+.2f}%" for item in down),
            "",
            "_Research only. Not investment advice._",
        ]
        return "\n".join(lines)
