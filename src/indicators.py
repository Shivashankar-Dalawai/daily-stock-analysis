"""Technical indicators shared by the pipeline, screening and backtests."""

from __future__ import annotations

from src.models import Bar, Indicators


def sma(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    window = values[-period:] if len(values) >= period else values
    return sum(window) / len(window)


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    result = values[0]
    for value in values[1:]:
        result = alpha * value + (1 - alpha) * result
    return result


def rsi(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        return 50.0
    gains, losses = [], []
    for prev, curr in zip(values[-period - 1 : -1], values[-period:]):
        delta = curr - prev
        gains.append(max(delta, 0.0))
        losses.append(max(-delta, 0.0))
    avg_gain = sum(gains) / period
    avg_loss = sum(losses) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def atr(bars: list[Bar], period: int = 14) -> float:
    if len(bars) <= period:
        return 0.0
    ranges = []
    for prev, curr in zip(bars[-period - 1 : -1], bars[-period:]):
        ranges.append(max(curr.high - curr.low, abs(curr.high - prev.close), abs(curr.low - prev.close)))
    return sum(ranges) / len(ranges)


def macd(values: list[float]) -> tuple[float, float]:
    if len(values) < 26:
        return 0.0, 0.0
    line = ema(values, 12) - ema(values, 26)
    signal = ema(values[-9:], 9)
    return line, signal


def snapshot(bars: list[Bar]) -> Indicators:
    closes = [bar.close for bar in bars]
    close = closes[-1]
    ma20 = sma(closes, 20)
    ma60 = sma(closes, 60)
    macd_line, macd_signal = macd(closes)
    window = bars[-40:]
    support = min(bar.low for bar in window)
    resistance = max(bar.high for bar in window)
    momentum = (close / closes[-21] - 1) * 100 if len(closes) > 21 else 0.0
    if close > ma20 > ma60:
        trend = "uptrend"
    elif close < ma20 < ma60:
        trend = "downtrend"
    else:
        trend = "range"
    return Indicators(
        close=round(close, 2),
        sma5=round(sma(closes, 5), 2),
        sma20=round(ma20, 2),
        sma60=round(ma60, 2),
        rsi14=round(rsi(closes), 2),
        macd=round(macd_line, 3),
        macd_signal=round(macd_signal, 3),
        atr14=round(atr(bars), 2),
        support=round(support, 2),
        resistance=round(resistance, 2),
        momentum_20d=round(momentum, 2),
        trend=trend,
    )
