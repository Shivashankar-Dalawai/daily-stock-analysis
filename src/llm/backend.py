"""LLM backend factory: OpenAI-compatible API with rule-engine fallback."""

from __future__ import annotations

import json
import logging
import urllib.request

from config import Settings
from src.llm.heuristic import HeuristicBackend

log = logging.getLogger(__name__)

REQUIRED_KEYS = {"score", "action", "stance", "summary", "risks", "catalysts", "checklist", "levels"}

SYSTEM_PROMPT = (
    "You are a cautious equity research analyst. Use only the supplied data. "
    "Reply with one JSON object and no markdown. Keys: score (0-100 integer), "
    "action (buy|hold|sell), stance (bullish|neutral|bearish), summary (2-3 sentences), "
    "risks (3 short strings), catalysts (3 short strings), checklist (4 short strings), "
    "levels (object with buy_low, buy_high, stop_loss, target as numbers)."
)


class OpenAICompatibleBackend:
    """Works with OpenAI, DeepSeek, Ollama and other compatible gateways."""

    name = "openai-compatible"

    def __init__(self, settings: Settings, fallback: HeuristicBackend) -> None:
        self.settings = settings
        self.fallback = fallback
        self.label = f"{settings.openai_model} (openai-compatible)"

    def analyse(self, context: dict) -> dict:
        payload = {
            "model": self.settings.openai_model,
            "temperature": 0.2,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": self._prompt(context)},
            ],
        }
        request = urllib.request.Request(
            f"{self.settings.openai_base_url}/chat/completions",
            data=json.dumps(payload).encode(),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.settings.openai_api_key}",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(request, timeout=self.settings.llm_timeout) as response:
                body = json.loads(response.read().decode())
            content = body["choices"][0]["message"]["content"]
            data = self._parse(content)
            return data
        except Exception as exc:
            log.warning("LLM call failed (%s), using rule engine", exc)
            result = self.fallback.analyse(context)
            result["summary"] += " (LLM unavailable, rule engine used.)"
            return result

    def _parse(self, content: str) -> dict:
        start, end = content.find("{"), content.rfind("}")
        if start < 0 or end <= start:
            raise ValueError("no JSON object in model output")
        data = json.loads(content[start : end + 1])
        if not REQUIRED_KEYS.issubset(data):
            raise ValueError("model output misses required keys")
        data["score"] = int(max(0, min(100, int(data["score"]))))
        if data["action"] not in {"buy", "hold", "sell"}:
            raise ValueError("bad action value")
        data["levels"] = {key: float(value) for key, value in data["levels"].items()}
        return data

    def _prompt(self, context: dict) -> str:
        ind = context["indicators"]
        quote = context["quote"]
        info = context["info"]
        news = "\n".join(f"- {item.title} ({item.source})" for item in context["news"]) or "- none"
        return (
            f"Stock: {info.name} ({info.symbol}), market {info.market}, currency {info.currency}\n"
            f"Price: {quote.price}, change: {quote.change_pct}%\n"
            f"Indicators: close {ind.close}, sma5 {ind.sma5}, sma20 {ind.sma20}, sma60 {ind.sma60}, "
            f"rsi14 {ind.rsi14}, macd {ind.macd}, macd_signal {ind.macd_signal}, atr14 {ind.atr14}, "
            f"support {ind.support}, resistance {ind.resistance}, momentum {ind.momentum_20d}%, "
            f"trend {ind.trend}\nNews:\n{news}\n"
        )


def build_backend(settings: Settings):
    fallback = HeuristicBackend()
    if settings.llm_enabled:
        return OpenAICompatibleBackend(settings, fallback)
    return fallback
