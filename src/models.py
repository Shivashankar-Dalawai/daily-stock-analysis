"""Shared data contracts used across providers, pipeline, API and UI."""

from __future__ import annotations

import datetime as dt
from dataclasses import asdict, dataclass, field
from typing import Any


def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


@dataclass
class SymbolInfo:
    symbol: str
    market: str
    currency: str
    name: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Quote:
    symbol: str
    name: str
    market: str
    price: float
    prev_close: float
    change_pct: float
    currency: str
    volume: int
    updated_at: str = field(default_factory=utc_now)
    source: str = "demo"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Bar:
    date: str
    open: float
    high: float
    low: float
    close: float
    volume: int

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class NewsItem:
    title: str
    source: str
    published_at: str
    url: str = ""
    summary: str = ""

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class Indicators:
    close: float
    sma5: float
    sma20: float
    sma60: float
    rsi14: float
    macd: float
    macd_signal: float
    atr14: float
    support: float
    resistance: float
    momentum_20d: float
    trend: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass
class AnalysisReport:
    symbol: str
    name: str
    market: str
    currency: str
    price: float
    change_pct: float
    score: int
    action: str          # buy | hold | sell
    stance: str          # bullish | neutral | bearish
    summary: str
    risks: list[str]
    catalysts: list[str]
    checklist: list[str]
    levels: dict[str, float]
    indicators: dict[str, Any]
    news: list[dict[str, Any]]
    model: str
    created_at: str = field(default_factory=utc_now)
    id: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_markdown(self) -> str:
        arrow = {"buy": "BUY", "hold": "HOLD", "sell": "SELL"}[self.action]
        lines = [
            f"# {self.name} ({self.symbol}) - {arrow}",
            "",
            f"- Price: {self.price:.2f} {self.currency} ({self.change_pct:+.2f}%)",
            f"- Score: {self.score}/100 | Stance: {self.stance} | Market: {self.market}",
            f"- Model: {self.model} | Generated: {self.created_at}",
            "",
            "## Conclusion",
            self.summary,
            "",
            "## Levels",
            f"- Entry zone: {self.levels.get('buy_low', 0):.2f} - {self.levels.get('buy_high', 0):.2f}",
            f"- Stop loss: {self.levels.get('stop_loss', 0):.2f}",
            f"- Target: {self.levels.get('target', 0):.2f}",
            "",
            "## Risks",
        ]
        lines += [f"- {item}" for item in self.risks] or ["- None detected"]
        lines += ["", "## Catalysts"]
        lines += [f"- {item}" for item in self.catalysts] or ["- None detected"]
        lines += ["", "## Checklist"]
        lines += [f"- [ ] {item}" for item in self.checklist]
        lines += ["", "## Indicators"]
        for key, value in self.indicators.items():
            if isinstance(value, float):
                lines.append(f"- {key}: {value:.2f}")
            else:
                lines.append(f"- {key}: {value}")
        if self.news:
            lines += ["", "## News"]
            for item in self.news:
                lines.append(f"- {item.get('title', '')} ({item.get('source', '')})")
        lines += ["", "---", "_Research only. Not investment advice._"]
        return "\n".join(lines)


@dataclass
class RunResult:
    started_at: str
    finished_at: str
    reports: list[AnalysisReport]
    notified: bool
    provider: str
    model: str

    def to_dict(self) -> dict[str, Any]:
        return {
            "started_at": self.started_at,
            "finished_at": self.finished_at,
            "notified": self.notified,
            "provider": self.provider,
            "model": self.model,
            "reports": [report.to_dict() for report in self.reports],
        }
