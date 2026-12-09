"""HTTP smoke test against a running server.

Usage: python main.py --serve (in one shell), then: python scripts/smoke_test.py
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request

BASE = "http://127.0.0.1:8000"
failures: list[str] = []


def call(method: str, path: str, payload: dict | None = None) -> dict:
    data = json.dumps(payload).encode() if payload is not None else None
    request = urllib.request.Request(
        BASE + path,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        body = response.read().decode()
    return json.loads(body)


def check(name: str, condition: bool, detail: str = "") -> None:
    if condition:
        print(f"PASS  {name} {detail}")
    else:
        failures.append(name)
        print(f"FAIL  {name} {detail}")


def text(path: str) -> str:
    with urllib.request.urlopen(BASE + path, timeout=20) as response:
        return response.read().decode()


def main() -> int:
    health = call("GET", "/api/v1/health")
    check("health", health.get("status") == "ok", f"analyses={health.get('analyses')}")

    run = call("POST", "/api/v1/analysis/run", {"symbols": ["AAPL", "600519"], "notify": False})
    reports = run.get("reports", [])
    check("analysis run", len(reports) == 2, f"provider={run.get('provider')} model={run.get('model')}")
    if reports:
        first = reports[0]
        keys = {"symbol", "score", "action", "levels", "indicators", "risks", "catalysts"}
        check("report shape", keys.issubset(first), f"{first.get('symbol')} {first.get('action')} {first.get('score')}")
        levels = first["levels"]
        check("level ordering", levels["stop_loss"] < levels["buy_low"] <= levels["buy_high"] <= levels["target"],
              str(levels))

    history = call("GET", "/api/v1/analysis/history?limit=5")
    check("history", history.get("count", 0) > 0, f"count={history.get('count')}")

    review = call("GET", "/api/v1/market/review")
    check("market review", len(review.get("indices", [])) == 6, review.get("date", ""))

    screen = call("POST", "/api/v1/screening/run", {"min_score": 0, "rsi_max": 100})
    check("screening", screen.get("count", 0) > 0, f"rows={screen.get('count')} errors={screen.get('errors')}")

    holding = call("POST", "/api/v1/portfolio", {"symbol": "AAPL", "quantity": 5, "avg_cost": 40})
    portfolio = call("GET", "/api/v1/portfolio")
    check("portfolio add", len(portfolio["positions"]) > 0, f"value={portfolio['totals']['market_value']}")
    call("DELETE", f"/api/v1/portfolio/{holding['id']}")

    alert = call("POST", "/api/v1/alerts", {"symbol": "AAPL", "metric": "price", "operator": ">", "threshold": 1})
    triggered = call("POST", "/api/v1/alerts/evaluate")
    check("alert evaluate", any(item["id"] == alert["id"] for item in triggered["triggered"]))
    call("DELETE", f"/api/v1/alerts/{alert['id']}")

    signals = call("GET", "/api/v1/signals")
    check("signals", len(signals.get("signals", [])) > 0, str(signals.get("counts")))

    backtest = call("POST", "/api/v1/backtest/run", {"symbol": "AAPL", "fast": 10, "slow": 30, "days": 365})
    curve = backtest.get("equity_curve", [])
    check("backtest", len(curve) > 5 and "total_return_pct" in backtest["metrics"],
          f"points={len(curve)} trades={backtest['metrics']['trade_count']}")

    agent = call("POST", "/api/v1/agent/ask", {"symbol": "AAPL", "strategy": "ma_cross", "question": "Trend?"})
    check("agent", bool(agent.get("answer")), agent.get("strategy", {}).get("signal", ""))

    info = call("GET", "/api/v1/system/info")
    check("system info", bool(info.get("providers")), str(info.get("providers")))

    page = text("/")
    check("web workspace", "Daily Stock Analysis" in page and "/app.js" in page)
    arch = text("/architecture")
    check("architecture page", "System architecture" in arch and "/architecture.svg" in arch)
    svg = text("/architecture.svg")
    check("architecture svg", "<svg" in svg and "Analysis pipeline" in svg)

    print()
    if failures:
        print(f"{len(failures)} check(s) failed: {', '.join(failures)}")
        return 1
    print("All smoke checks passed.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except urllib.error.URLError as exc:
        print(f"Cannot reach {BASE}: {exc}")
        sys.exit(2)
