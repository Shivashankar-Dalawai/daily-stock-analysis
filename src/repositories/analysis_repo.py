"""Persistence for analysis reports."""

from __future__ import annotations

import json

from src.models import AnalysisReport
from src.storage import Database


class AnalysisRepository:
    def __init__(self, db: Database) -> None:
        self.db = db

    def save(self, report: AnalysisReport) -> AnalysisReport:
        payload = json.dumps(report.to_dict(), ensure_ascii=False)
        with self.db.session() as connection:
            cursor = connection.execute(
                "INSERT INTO analyses (symbol, name, market, score, action, stance, summary, model, payload, created_at) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (
                    report.symbol,
                    report.name,
                    report.market,
                    report.score,
                    report.action,
                    report.stance,
                    report.summary,
                    report.model,
                    payload,
                    report.created_at,
                ),
            )
            report.id = int(cursor.lastrowid)
        return report

    def get(self, report_id: int) -> dict | None:
        with self.db.session() as connection:
            row = connection.execute("SELECT payload FROM analyses WHERE id = ?", (report_id,)).fetchone()
        return json.loads(row["payload"]) if row else None

    def list_reports(self, limit: int = 50, symbol: str | None = None) -> list[dict]:
        query = "SELECT payload FROM analyses"
        params: list = []
        if symbol:
            query += " WHERE symbol = ?"
            params.append(symbol.strip().upper())
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        with self.db.session() as connection:
            rows = connection.execute(query, params).fetchall()
        return [json.loads(row["payload"]) for row in rows]

    def latest_per_symbol(self, limit: int = 100) -> list[dict]:
        seen: set[str] = set()
        latest: list[dict] = []
        for report in self.list_reports(limit=limit):
            if report["symbol"] in seen:
                continue
            seen.add(report["symbol"])
            latest.append(report)
        return latest

    def count(self) -> int:
        with self.db.session() as connection:
            row = connection.execute("SELECT COUNT(*) AS total FROM analyses").fetchone()
        return int(row["total"])
