"""Run coordinator: one-off analysis, market review, scheduler or web server."""

from __future__ import annotations

import argparse
import datetime as dt
import logging
import sys
import time

from config import settings
from src.api.deps import get_services
from src.notification import build_dashboard_markdown

log = logging.getLogger("dsa")


def run_analysis(symbols: list[str], notify: bool, save: bool = True, use_news: bool = True) -> int:
    services = get_services()
    result = services.pipeline.run(symbols, use_news=use_news, save=save)
    if not result.reports:
        print("No reports were generated. Check the symbols and logs.")
        return 1
    dashboard = build_dashboard_markdown(result.reports)
    print(dashboard)
    if notify:
        outcome = services.notifier.send(dashboard)
        print(f"\nNotification: delivered={outcome['delivered']} failed={outcome['failed']}")
    return 0


def run_market_review(notify: bool) -> int:
    services = get_services()
    review = services.market_review.build(force=True)
    print(review["markdown"])
    if notify:
        outcome = services.notifier.send(review["markdown"])
        print(f"\nNotification: delivered={outcome['delivered']} failed={outcome['failed']}")
    return 0


def serve(host: str, port: int) -> int:
    import uvicorn

    print(f"Web workspace: http://{host}:{port}")
    print(f"API docs:      http://{host}:{port}/docs")
    uvicorn.run("src.api.app:app", host=host, port=port, log_level="info")
    return 0


def schedule(symbols: list[str], notify: bool) -> int:
    hour, minute = (int(part) for part in settings.run_at.split(":"))
    print(f"Scheduler active. Run time {settings.run_at} local. Symbols: {', '.join(symbols)}")
    while True:
        now = dt.datetime.now()
        target = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
        if target <= now:
            target += dt.timedelta(days=1)
        wait = (target - now).total_seconds()
        print(f"Next run at {target:%Y-%m-%d %H:%M} ({wait / 3600:.1f} h)")
        try:
            time.sleep(wait)
            run_analysis(symbols, notify)
        except KeyboardInterrupt:
            print("Scheduler stopped.")
            return 0


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Daily Stock Analysis - multi-market research clone")
    parser.add_argument("--stocks", help="Comma separated symbols, e.g. 600519,hk00700,AAPL")
    parser.add_argument("--notify", dest="notify", action="store_true", default=None)
    parser.add_argument("--no-notify", dest="notify", action="store_false")
    parser.add_argument("--dry-run", action="store_true", help="Do not save or notify")
    parser.add_argument("--market-review", action="store_true", help="Only build the market review")
    parser.add_argument("--schedule", action="store_true", help="Run daily at DSA_RUN_AT")
    parser.add_argument("--serve", action="store_true", help="Run the API and web workspace")
    parser.add_argument("--webui", action="store_true", help="Alias for --serve")
    parser.add_argument("--webui-only", action="store_true", help="Alias for --serve")
    parser.add_argument("--host", default=settings.host)
    parser.add_argument("--port", type=int, default=settings.port)
    parser.add_argument("--debug", action="store_true")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.debug else logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    symbols = (
        [item.strip() for item in args.stocks.split(",") if item.strip()]
        if args.stocks
        else list(settings.watchlist)
    )
    notify = settings.notify if args.notify is None else args.notify

    if args.serve or args.webui or args.webui_only:
        return serve(args.host, args.port)
    if args.market_review:
        return run_market_review(notify)
    if args.schedule:
        return schedule(symbols, notify)
    if args.dry_run:
        return run_analysis(symbols, notify=False, save=False)
    return run_analysis(symbols, notify=notify)


if __name__ == "__main__":
    sys.exit(main())
