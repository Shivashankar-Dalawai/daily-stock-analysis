"""Portfolio tracking with live valuation."""

from __future__ import annotations

from data_provider.base import ProviderChain, resolve_symbol
from src.models import utc_now
from src.services.quote_cache import cached_quote
from src.storage import Database


class PortfolioService:
    def __init__(self, db: Database, chain: ProviderChain) -> None:
        self.db = db
        self.chain = chain

    def add(self, symbol: str, quantity: float, avg_cost: float) -> dict:
        info = resolve_symbol(symbol)
        if quantity <= 0 or avg_cost <= 0:
            raise ValueError("quantity and avg_cost must be positive")
        with self.db.session() as connection:
            existing = connection.execute(
                "SELECT id, quantity, avg_cost FROM holdings WHERE symbol = ?", (info.symbol,)
            ).fetchone()
            if existing:
                total_qty = existing["quantity"] + quantity
                avg = (existing["quantity"] * existing["avg_cost"] + quantity * avg_cost) / total_qty
                connection.execute(
                    "UPDATE holdings SET quantity = ?, avg_cost = ? WHERE symbol = ?",
                    (total_qty, avg, info.symbol),
                )
                holding_id = existing["id"]
            else:
                cursor = connection.execute(
                    "INSERT INTO holdings (symbol, quantity, avg_cost, created_at) VALUES (?, ?, ?, ?)",
                    (info.symbol, quantity, avg_cost, utc_now()),
                )
                holding_id = int(cursor.lastrowid)
        return {"id": holding_id, "symbol": info.symbol, "quantity": quantity, "avg_cost": avg_cost}

    def remove(self, holding_id: int) -> bool:
        with self.db.session() as connection:
            cursor = connection.execute("DELETE FROM holdings WHERE id = ?", (holding_id,))
        return cursor.rowcount > 0

    def list_positions(self) -> dict:
        with self.db.session() as connection:
            rows = connection.execute(
                "SELECT id, symbol, quantity, avg_cost FROM holdings ORDER BY id"
            ).fetchall()
        positions = []
        total_cost = total_value = 0.0
        for row in rows:
            try:
                quote = cached_quote(self.chain, row["symbol"])
                price = quote.price
                change_pct = quote.change_pct
                name = quote.name
                currency = quote.currency
            except Exception:
                price = row["avg_cost"]
                change_pct = 0.0
                name = row["symbol"]
                currency = "USD"
            cost = row["quantity"] * row["avg_cost"]
            value = row["quantity"] * price
            total_cost += cost
            total_value += value
            positions.append(
                {
                    "id": row["id"],
                    "symbol": row["symbol"],
                    "name": name,
                    "currency": currency,
                    "quantity": round(row["quantity"], 4),
                    "avg_cost": round(row["avg_cost"], 2),
                    "price": round(price, 2),
                    "change_pct": change_pct,
                    "market_value": round(value, 2),
                    "cost": round(cost, 2),
                    "pnl": round(value - cost, 2),
                    "pnl_pct": round((value / cost - 1) * 100, 2) if cost else 0.0,
                }
            )
        return {
            "positions": positions,
            "totals": {
                "cost": round(total_cost, 2),
                "market_value": round(total_value, 2),
                "pnl": round(total_value - total_cost, 2),
                "pnl_pct": round((total_value / total_cost - 1) * 100, 2) if total_cost else 0.0,
            },
        }
