"""Simple SMA crossover backtest with equity curve and metrics."""

from __future__ import annotations

from data_provider.base import ProviderChain, resolve_symbol
from src.models import Bar


def _sma(closes: list[float], index: int, period: int) -> float:
    window = closes[index - period + 1 : index + 1]
    return sum(window) / len(window)


class BacktestService:
    def __init__(self, chain: ProviderChain) -> None:
        self.chain = chain

    def run(
        self,
        symbol: str,
        fast: int = 10,
        slow: int = 30,
        capital: float = 100_000.0,
        days: int = 365,
    ) -> dict:
        if fast < 2 or slow <= fast:
            raise ValueError("require fast >= 2 and slow > fast")
        info = resolve_symbol(symbol)
        bars: list[Bar] = self.chain.get_bars(info, days=max(days, slow * 4))
        if len(bars) < slow + 3:
            raise ValueError("not enough history for this parameter set")
        closes = [bar.close for bar in bars]

        cash, shares = capital, 0.0
        entry_price = 0.0
        entry_date = ""
        trades: list[dict] = []
        curve: list[dict] = []

        for index in range(slow, len(bars)):
            price = closes[index]
            fast_now = _sma(closes, index, fast)
            slow_now = _sma(closes, index, slow)
            fast_prev = _sma(closes, index - 1, fast)
            slow_prev = _sma(closes, index - 1, slow)
            day = bars[index].date

            if shares == 0 and fast_prev <= slow_prev and fast_now > slow_now:
                shares = cash / price
                cash = 0.0
                entry_price, entry_date = price, day
            elif shares > 0 and fast_prev >= slow_prev and fast_now < slow_now:
                cash = shares * price
                trades.append(
                    {
                        "entry_date": entry_date,
                        "exit_date": day,
                        "entry": round(entry_price, 2),
                        "exit": round(price, 2),
                        "pnl_pct": round((price / entry_price - 1) * 100, 2),
                    }
                )
                shares = 0.0
            curve.append({"date": day, "equity": round(cash + shares * price, 2)})

        final_equity = cash + shares * closes[-1]
        if shares > 0:
            trades.append(
                {
                    "entry_date": entry_date,
                    "exit_date": bars[-1].date,
                    "entry": round(entry_price, 2),
                    "exit": round(closes[-1], 2),
                    "pnl_pct": round((closes[-1] / entry_price - 1) * 100, 2),
                    "open": True,
                }
            )

        peak = -1.0
        max_drawdown = 0.0
        for point in curve:
            peak = max(peak, point["equity"])
            if peak > 0:
                max_drawdown = max(max_drawdown, (peak - point["equity"]) / peak * 100)

        wins = [trade for trade in trades if trade["pnl_pct"] > 0]
        buy_hold = (closes[-1] / closes[slow] - 1) * 100

        return {
            "symbol": info.symbol,
            "name": info.name,
            "market": info.market,
            "currency": info.currency,
            "params": {"fast": fast, "slow": slow, "capital": capital, "days": days},
            "metrics": {
                "total_return_pct": round((final_equity / capital - 1) * 100, 2),
                "buy_hold_pct": round(buy_hold, 2),
                "max_drawdown_pct": round(max_drawdown, 2),
                "win_rate_pct": round(len(wins) / len(trades) * 100, 2) if trades else 0.0,
                "trade_count": len(trades),
                "final_equity": round(final_equity, 2),
            },
            "trades": trades[-20:],
            "equity_curve": curve[:: max(1, len(curve) // 120)],
        }
