"""Notification routing and decision-dashboard rendering."""

from __future__ import annotations

import datetime as dt
import logging

from src.models import AnalysisReport
from src.notification_sender import build_channels

log = logging.getLogger(__name__)


def build_dashboard_markdown(reports: list[AnalysisReport], title: str | None = None) -> str:
    heading = title or f"{dt.date.today().isoformat()} Daily Decision Dashboard"
    lines = [f"# {heading}", ""]
    counts = {key: sum(1 for report in reports if report.action == key) for key in ("buy", "hold", "sell")}
    lines.append(f"Analysed {len(reports)} stocks | BUY {counts['buy']} | HOLD {counts['hold']} | SELL {counts['sell']}")
    lines.append("")
    for report in reports:
        lines += [
            f"## {report.name} ({report.symbol})",
            f"- {report.action.upper()} | score {report.score}/100 | {report.stance}",
            f"- Price {report.price:.2f} {report.currency} ({report.change_pct:+.2f}%)",
            f"- {report.summary}",
            f"- Entry {report.levels.get('buy_low', 0):.2f}-{report.levels.get('buy_high', 0):.2f} | "
            f"Stop {report.levels.get('stop_loss', 0):.2f} | Target {report.levels.get('target', 0):.2f}",
        ]
        for risk in report.risks[:2]:
            lines.append(f"- Risk: {risk}")
        lines.append("")
    lines += ["---", f"Generated {dt.datetime.now():%Y-%m-%d %H:%M} | Research only. Not investment advice."]
    return "\n".join(lines)


class NotificationRouter:
    def __init__(self, settings) -> None:
        self.channels = build_channels(settings)

    @property
    def active(self) -> list[str]:
        return [channel.name for channel in self.channels]

    def send(self, markdown: str) -> dict:
        delivered, failed = [], []
        for channel in self.channels:
            try:
                channel.send(markdown)
                delivered.append(channel.name)
            except Exception as exc:
                log.warning("channel %s failed: %s", channel.name, exc)
                failed.append(f"{channel.name}: {exc}")
        return {"delivered": delivered, "failed": failed}
