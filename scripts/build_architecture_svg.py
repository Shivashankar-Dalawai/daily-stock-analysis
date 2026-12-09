"""Generate web/architecture.svg: layered architecture of the clone.

Usage: python scripts/build_architecture_svg.py
"""

from __future__ import annotations

import html
import pathlib
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "architecture.svg"

CANVAS_W = 1340
NODE_W = 210
NODE_H = 76
TOP = 186
GAP = 112
COL_X = [30, 290, 550, 810, 1070]

TONES = {
    "client": ("#0e2a3f", "#38bdf8"),
    "api": ("#2b2210", "#fbbf24"),
    "core": ("#2b1226", "#f472b6"),
    "input": ("#0c2b21", "#34d399"),
    "state": ("#1e1a33", "#a78bfa"),
    "external": ("#161d29", "#94a3b8"),
}

COLUMNS = [
    ("01 - CLIENTS", "client"),
    ("02 - INTERFACE", "api"),
    ("03 - ANALYSIS WORKFLOW", "core"),
    ("04 - RESEARCH INPUTS", "input"),
    ("05 - STATE & DELIVERY", "state"),
]


@dataclass
class Node:
    key: str
    title: str
    sub: str
    col: int
    row: int
    tone: str
    extras: list[str] = field(default_factory=list)


NODES = [
    Node("web", "Web workspace", "web/index.html + app.js", 0, 0, "client"),
    Node("cli", "CLI coordinator", "main.py", 0, 1, "client"),
    Node("scheduler", "Scheduler", "DSA_RUN_AT daily loop", 0, 2, "client"),
    Node("clients", "REST clients", "curl / agents / bots", 0, 3, "client"),
    Node("fastapi", "FastAPI app", "src/api/app.py", 1, 0, "api"),
    Node("routers", "API routers", "src/api/v1/endpoints/", 1, 1, "api"),
    Node("registry", "Service registry", "src/api/deps.py", 1, 2, "api"),
    Node("pipeline", "Analysis pipeline", "src/core/pipeline.py", 2, 0, "core"),
    Node("indicators", "Indicator engine", "src/indicators.py", 2, 1, "core"),
    Node("agent", "Agent orchestrator", "src/agent/orchestrator.py", 2, 2, "core"),
    Node("products", "Decision services", "screening / alerts / portfolio / signals / backtest / review", 2, 3, "core"),
    Node("providers", "Provider chain", "demo -> Stooq fallback", 3, 0, "input"),
    Node("news", "News search", "src/search_service.py", 3, 1, "input"),
    Node("llm", "LLM backend", "src/llm/backend.py", 3, 2, "input"),
    Node("storage", "SQLite storage", "analyses / holdings / alerts", 4, 0, "state"),
    Node("notifier", "Notification router", "src/notification.py", 4, 1, "state"),
    Node("channels", "Delivery channels", "console / webhook / telegram", 4, 2, "state"),
]

EDGES = [
    ("web", "fastapi", "HTTP"),
    ("clients", "fastapi", ""),
    ("cli", "pipeline", ""),
    ("scheduler", "pipeline", ""),
    ("fastapi", "routers", ""),
    ("routers", "pipeline", "run"),
    ("pipeline", "indicators", ""),
    ("pipeline", "agent", ""),
    ("agent", "llm", ""),
    ("pipeline", "providers", "quotes"),
    ("pipeline", "news", "headlines"),
    ("pipeline", "products", ""),
    ("products", "providers", ""),
    ("pipeline", "storage", "save report"),
    ("products", "storage", ""),
    ("pipeline", "notifier", "dashboard"),
    ("notifier", "channels", ""),
]


def node_y(node: Node) -> int:
    return TOP + node.row * GAP


def node_rect(node: Node) -> tuple[int, int, int, int]:
    if node.col < 0:
        return (0, 0, 0, 0)
    return (COL_X[node.col], node_y(node), NODE_W, NODE_H)


def find(key: str) -> Node:
    return next(node for node in NODES if node.key == key)


def esc(text: str) -> str:
    return html.escape(text, quote=True)


def wrap(text: str, width: int = 26) -> list[str]:
    words, lines, current = text.split(), [], ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if len(candidate) > width and current:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines


def node_svg(node: Node) -> str:
    x, y, w, h = node_rect(node)
    fill, stroke = TONES[node.tone]
    lines = wrap(node.title, 24)
    title_lines = lines[:2]
    parts = [
        f'<g class="node node-{node.tone}">',
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="{fill}" fill-opacity="0.55" '
        f'stroke="{stroke}" stroke-opacity="0.65"/>',
        f'<rect x="{x}" y="{y}" width="4" height="{h}" rx="2" fill="{stroke}"/>',
    ]
    text_y = y + 26 if len(title_lines) == 1 else y + 21
    for index, line in enumerate(title_lines):
        parts.append(
            f'<text x="{x + 16}" y="{text_y + index * 17}" fill="#e8eefc" font-size="13.5" '
            f'font-weight="600">{esc(line)}</text>'
        )
    sub_y = y + h - 16 if len(title_lines) == 1 else y + h - 13
    for index, line in enumerate(wrap(node.sub, 34)[:2]):
        parts.append(
            f'<text x="{x + 16}" y="{sub_y + index * 12}" fill="#8fa3c4" font-size="9.5" '
            f'font-family="Consolas, monospace">{esc(line)}</text>'
        )
    parts.append("</g>")
    return "\n".join(parts)


def edge_svg(source: str, target: str, label: str, bus: dict) -> str:
    a, b = find(source), find(target)
    stroke = "#5b7091"
    if a.col == b.col:
        ax = COL_X[a.col] + NODE_W // 2
        ay = node_y(a) + NODE_H if node_y(b) > node_y(a) else node_y(a)
        by = node_y(b) if node_y(b) > node_y(a) else node_y(b) + NODE_H
        return (
            f'<path d="M{ax},{ay} L{ax},{by}" fill="none" stroke="{stroke}" '
            f'stroke-width="1.4" marker-end="url(#arrow)"/>'
        )
    if b.col == a.col + 1:
        ax = COL_X[a.col] + NODE_W
        ay = node_y(a) + NODE_H // 2
        bx = COL_X[b.col]
        by = node_y(b) + NODE_H // 2
        mid = (ax + bx) / 2
        path = f"M{ax},{ay} C{mid},{ay} {mid},{by} {bx},{by}"
        label_svg = ""
        if label:
            label_svg = (
                f'<text x="{mid}" y="{(ay + by) / 2 - 7}" text-anchor="middle" fill="#8fa3c4" '
                f'font-size="9">{esc(label)}</text>'
            )
        return (
            f'<path d="{path}" fill="none" stroke="{stroke}" stroke-width="1.4" '
            f'marker-end="url(#arrow)"/>{label_svg}'
        )
    # Cross-layer edge: travel down the column gap, along a lane below the node area and
    # up the right margin, then enter the target from its right edge. No node box is crossed.
    index = bus.get((source, target), 0)
    lane = 636 + 14 * index
    gap_x = COL_X[a.col] + NODE_W + 24
    margin_x = 1296 + 12 * index
    ax = COL_X[a.col] + NODE_W
    ay = node_y(a) + NODE_H // 2
    bx = COL_X[b.col] + NODE_W
    by = node_y(b) + NODE_H // 2
    return (
        f'<path d="M{ax},{ay} H{gap_x} V{lane} H{margin_x} V{by} H{bx}" fill="none" stroke="{stroke}" '
        f'stroke-width="1.3" stroke-dasharray="4 4" marker-end="url(#arrow)"/>'
    )


def build() -> str:
    # Give every skip edge its own horizontal lane so lines do not overlap.
    bus: dict[tuple[str, str], int] = {}
    index = 0
    for source, target, _ in EDGES:
        a, b = find(source), find(target)
        if b.col > a.col + 1:
            bus[(source, target)] = index
            index += 1

    width = 1340
    height = TOP + 3 * GAP + NODE_H + 150
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}" role="img" aria-label="Daily Stock Analysis architecture">',
        "<defs>",
        '<marker id="arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#6b82a6"/></marker>',
        '<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">'
        '<stop offset="0%" stop-color="#070c15"/><stop offset="55%" stop-color="#0a1220"/>'
        '<stop offset="100%" stop-color="#0b0f1a"/></linearGradient>',
        "</defs>",
        f'<rect width="{width}" height="{height}" fill="url(#bg)"/>',
        '<text x="30" y="46" fill="#e8eefc" font-family="Segoe UI, Arial, sans-serif" font-size="22" '
        'font-weight="700">Daily Stock Analysis - system architecture</text>',
        '<text x="30" y="70" fill="#8fa3c4" font-family="Segoe UI, Arial, sans-serif" font-size="12">'
        "Multi-market research workflow: clients -> API -> pipeline -> inputs -> state and delivery.</text>",
        '<text x="30" y="88" fill="#5f7392" font-family="Consolas, monospace" font-size="10">'
        "Reimplementation of github.com/zhulinsen/daily_stock_analysis (MIT).</text>",
    ]

    # Column captions and subtle dividers.
    for index, (caption, _) in enumerate(COLUMNS):
        x = COL_X[index]
        parts.append(
            f'<text x="{x}" y="168" fill="#7f92b0" font-size="10" letter-spacing="1.5">{esc(caption)}</text>'
        )
        parts.append(
            f'<line x1="{x}" y1="176" x2="{x + NODE_W}" y2="176" stroke="#1f2c40" stroke-width="1"/>'
        )

    parts += [edge_svg(source, target, label, bus) for source, target, label in EDGES]

    parts += [node_svg(node) for node in NODES if node.col >= 0]

    legend_x = 30
    parts.append(
        f'<text x="{legend_x}" y="{height - 46}" fill="#6b7f9e" font-size="10">'
        "Solid arrow = direct call. Dashed arrow = cross-layer read or write. "
        "Every box is a real module in this repository.</text>"
    )
    parts.append(
        f'<text x="{legend_x}" y="{height - 26}" fill="#4f6382" font-size="9.5">'
        "Not drawn: outer market and news feeds, the LLM HTTP API and notification recipients "
        "(reachable through the provider chain, news search, LLM backend and delivery channels).</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts)


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    svg = build()
    ET.fromstring(svg)  # fail fast on malformed XML
    OUT.write_text(svg, encoding="utf-8")
    print(f"wrote {OUT} ({OUT.stat().st_size} bytes, XML valid)")


if __name__ == "__main__":
    main()
