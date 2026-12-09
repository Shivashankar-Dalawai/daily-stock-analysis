"""Strategy scoring helpers used by the analyst, screener and signals."""

from __future__ import annotations

from src.models import Indicators

STRATEGIES = {
    "ma_cross": "Moving-average alignment (5/20/60)",
    "momentum": "20-day price momentum",
    "mean_reversion": "RSI mean reversion",
    "breakout": "Range breakout near resistance",
    "risk_first": "Trend plus volatility guardrail",
}


def technical_score(indicators: Indicators, sentiment: float = 0.0) -> int:
    score = 50.0
    score += 12 if indicators.close > indicators.sma20 else -12
    score += 8 if indicators.sma20 > indicators.sma60 else -8
    score += 6 if indicators.macd > indicators.macd_signal else -6
    if indicators.rsi14 < 35:
        score += 6
    elif indicators.rsi14 > 70:
        score -= 8
    score += max(-10.0, min(10.0, indicators.momentum_20d / 2))
    score += sentiment * 8
    return int(max(5, min(95, round(score))))


def classify(score: int) -> tuple[str, str]:
    if score >= 66:
        return "buy", "bullish"
    if score <= 42:
        return "sell", "bearish"
    return "hold", "neutral"


def strategy_view(name: str, indicators: Indicators, quote_price: float) -> dict:
    """Explain one built-in strategy against the current snapshot."""
    if name == "ma_cross":
        signal = "buy" if indicators.close > indicators.sma20 > indicators.sma60 else (
            "sell" if indicators.close < indicators.sma20 < indicators.sma60 else "hold"
        )
        reason = f"Close {indicators.close:.2f} vs SMA20 {indicators.sma20:.2f} and SMA60 {indicators.sma60:.2f}."
    elif name == "momentum":
        signal = "buy" if indicators.momentum_20d > 2 else ("sell" if indicators.momentum_20d < -2 else "hold")
        reason = f"20-day momentum is {indicators.momentum_20d:+.2f}%."
    elif name == "mean_reversion":
        signal = "buy" if indicators.rsi14 < 35 else ("sell" if indicators.rsi14 > 70 else "hold")
        reason = f"RSI(14) is {indicators.rsi14:.1f}."
    elif name == "breakout":
        near = abs(quote_price - indicators.resistance) / max(indicators.resistance, 1) < 0.02
        signal = "buy" if near and indicators.momentum_20d > 0 else "hold"
        reason = f"Price is {quote_price:.2f}, 40-day resistance is {indicators.resistance:.2f}."
    elif name == "risk_first":
        volatile = indicators.atr14 / max(indicators.close, 1) > 0.035
        signal = "hold" if volatile else ("buy" if indicators.trend == "uptrend" else "sell")
        reason = f"Trend is {indicators.trend}; ATR is {indicators.atr14:.2f}."
    else:
        raise KeyError(name)
    return {"strategy": name, "signal": signal, "reason": reason}
