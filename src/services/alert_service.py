"""Price and indicator alerts."""

from __future__ import annotations

import operator

from data_provider.base import ProviderChain, resolve_symbol
from src.indicators import snapshot
from src.models import utc_now
from src.services.quote_cache import cached_quote
from src.storage import Database

METRICS = {"price", "change_pct", "rsi14"}
OPERATORS = {">": operator.gt, ">=": operator.ge, "<": operator.lt, "<=": operator.le}


class AlertService:
    def __init__(self, db: Database, chain: ProviderChain) -> None:
        self.db = db
        self.chain = chain

    def create(self, symbol: str, metric: str, op: str, threshold: float, note: str = "") -> dict:
        info = resolve_symbol(symbol)
        if metric not in METRICS:
            raise ValueError(f"metric must be one of {sorted(METRICS)}")
        if op not in OPERATORS:
            raise ValueError(f"operator must be one of {sorted(OPERATORS)}")
        with self.db.session() as connection:
            cursor = connection.execute(
                "INSERT INTO alerts (symbol, metric, operator, threshold, note, active, created_at) "
                "VALUES (?, ?, ?, ?, ?, 1, ?)",
                (info.symbol, metric, op, float(threshold), note, utc_now()),
            )
            alert_id = int(cursor.lastrowid)
        return {
            "id": alert_id,
            "symbol": info.symbol,
            "metric": metric,
            "operator": op,
            "threshold": threshold,
            "note": note,
            "active": True,
            "last_triggered": None,
        }

    def list_alerts(self) -> list[dict]:
        with self.db.session() as connection:
            rows = connection.execute(
                "SELECT id, symbol, metric, operator, threshold, note, active, last_triggered, created_at "
                "FROM alerts ORDER BY id DESC"
            ).fetchall()
        return [dict(row) for row in rows]

    def delete(self, alert_id: int) -> bool:
        with self.db.session() as connection:
            cursor = connection.execute("DELETE FROM alerts WHERE id = ?", (alert_id,))
        return cursor.rowcount > 0

    def evaluate(self) -> dict:
        triggered = []
        errors = []
        for alert in self.list_alerts():
            if not alert["active"]:
                continue
            try:
                info = resolve_symbol(alert["symbol"])
                quote = cached_quote(self.chain, info.symbol)
                if alert["metric"] == "price":
                    value = quote.price
                elif alert["metric"] == "change_pct":
                    value = quote.change_pct
                else:
                    value = snapshot(self.chain.get_bars(info)).rsi14
            except Exception as exc:
                errors.append(f"{alert['symbol']}: {exc}")
                continue
            if OPERATORS[alert["operator"]](value, alert["threshold"]):
                triggered.append(
                    {
                        "id": alert["id"],
                        "symbol": alert["symbol"],
                        "metric": alert["metric"],
                        "value": round(float(value), 2),
                        "threshold": alert["threshold"],
                        "operator": alert["operator"],
                        "note": alert["note"],
                    }
                )
                with self.db.session() as connection:
                    connection.execute(
                        "UPDATE alerts SET last_triggered = ? WHERE id = ?", (utc_now(), alert["id"])
                    )
        return {"triggered": triggered, "errors": errors}
