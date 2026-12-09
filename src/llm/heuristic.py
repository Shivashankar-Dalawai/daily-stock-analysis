"""Offline rule-based analyst. No API key needed, fully deterministic."""

from __future__ import annotations

from src.agent.strategies import classify, technical_score
from src.models import Indicators, NewsItem, Quote, SymbolInfo
from src.search_service import sentiment_score


class HeuristicBackend:
    name = "rule-engine"
    label = "rule-engine (offline)"

    def analyse(self, context: dict) -> dict:
        info: SymbolInfo = context["info"]
        quote: Quote = context["quote"]
        ind: Indicators = context["indicators"]
        news: list[NewsItem] = context["news"]
        sentiment = sentiment_score([item.title for item in news])
        score = technical_score(ind, sentiment)
        action, stance = classify(score)

        buy_low = round(min(ind.support, ind.close * 0.99), 2)
        buy_high = round(max(buy_low, ind.close * 1.003), 2)
        stop_loss = round(min(buy_low * 0.97, ind.close - ind.atr14 * 2.2), 2)
        target = round(max(ind.resistance * 1.02, ind.close + ind.atr14 * 2.5), 2)

        risks: list[str] = []
        if ind.rsi14 > 70:
            risks.append(f"RSI {ind.rsi14:.1f} is overbought; a pullback is possible.")
        if ind.close < ind.sma20:
            risks.append("Price is below the 20-day average, so the short trend is weak.")
        if ind.macd < ind.macd_signal:
            risks.append("MACD is below its signal line, which points to fading momentum.")
        if ind.atr14 / max(ind.close, 1) > 0.03:
            risks.append("Volatility is high; keep the position size small.")
        negative = [item.title for item in news if sentiment_score([item.title]) < 0]
        if negative:
            risks.append(f"Negative news flow: {negative[0]}")
        risks.append("Macro or policy news can move the price against the technical setup.")

        catalysts: list[str] = []
        if ind.trend == "uptrend":
            catalysts.append("Price is above both the 20-day and 60-day averages.")
        if ind.macd > ind.macd_signal:
            catalysts.append("MACD is above its signal line, which shows positive momentum.")
        if ind.rsi14 < 35:
            catalysts.append("Low RSI gives room for a mean-reversion bounce.")
        positive = [item.title for item in news if sentiment_score([item.title]) > 0]
        if positive:
            catalysts.append(f"Positive news flow: {positive[0]}")
        if not catalysts:
            catalysts.append("No clear catalyst yet; wait for a volume breakout.")

        summary = (
            f"{info.name} ({info.symbol}) trades at {quote.price:.2f} {info.currency} "
            f"({quote.change_pct:+.2f}%). The trend is {ind.trend}, RSI(14) is {ind.rsi14:.1f} "
            f"and the 20-day momentum is {ind.momentum_20d:+.2f}%. "
            f"The model gives {score}/100 and a {action.upper()} stance."
        )

        return {
            "score": score,
            "action": action,
            "stance": stance,
            "summary": summary,
            "risks": risks[:4],
            "catalysts": catalysts[:3],
            "checklist": [
                "Confirm the market trend on the daily chart.",
                "Use the entry zone, not a single price.",
                "Set the stop loss before you enter.",
                "Check position size against total capital.",
            ],
            "levels": {
                "buy_low": buy_low,
                "buy_high": buy_high,
                "stop_loss": stop_loss,
                "target": target,
            },
        }
