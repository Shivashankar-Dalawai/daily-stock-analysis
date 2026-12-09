/* Daily Stock Analysis - web workspace client */

const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

const VIEW_META = {
  overview: ["Overview", "Daily decision dashboard across CN, HK, US, JP, KR, TW and AU markets."],
  analyze: ["Analyze", "Run the AI-assisted pipeline on one or more tickers, then ask a strategy question."],
  screening: ["Screening", "Filter the research universe by technical score, trend and RSI."],
  portfolio: ["Portfolio", "Holdings, live valuation and unrealised profit and loss."],
  alerts: ["Alerts", "Price, day-change and RSI rules evaluated on demand."],
  signals: ["Signals", "Decision signals from the latest stored analyses."],
  backtest: ["Backtest", "SMA crossover simulation with an equity curve and trade log."],
};

const nf = new Intl.NumberFormat("en-US", { maximumFractionDigits: 2, minimumFractionDigits: 2 });
const money = (value) => (value === null || value === undefined || Number.isNaN(Number(value)) ? "-" : nf.format(Number(value)));
const signed = (value) => (Number(value) > 0 ? "+" : "") + Number(value).toFixed(2);
const tone = (value) => (Number(value) > 0 ? "up" : Number(value) < 0 ? "down" : "flat");
const esc = (value) =>
  String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
const when = (iso) => {
  if (!iso) return "-";
  const date = new Date(iso);
  return Number.isNaN(date.getTime()) ? iso : date.toLocaleString(undefined, { month: "short", day: "2-digit", hour: "2-digit", minute: "2-digit" });
};

async function api(path, options = {}) {
  const response = await fetch(path, { headers: { "Content-Type": "application/json" }, ...options });
  if (!response.ok) {
    let detail = `${response.status} ${response.statusText}`;
    try {
      const body = await response.json();
      if (body.detail) detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch (_) { /* keep status text */ }
    throw new Error(detail);
  }
  return response.json();
}

let toastTimer = null;
function toast(message, kind = "ok") {
  const node = $("#toast");
  node.textContent = message;
  node.className = `toast show ${kind}`;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { node.className = "toast"; }, 4200);
}

function badge(action) {
  const safe = ["buy", "hold", "sell"].includes(action) ? action : "hold";
  return `<span class="badge ${safe}">${esc(action)}</span>`;
}

/* ---------------- Routing ---------------- */

function activateView(view) {
  if (!VIEW_META[view]) view = "overview";
  $$(".nav-item[data-view]").forEach((button) => button.classList.toggle("active", button.dataset.view === view));
  $$(".view").forEach((section) => section.classList.toggle("active", section.id === `view-${view}`));
  const [title, subtitle] = VIEW_META[view];
  $("#view-title").textContent = title;
  $("#view-sub").textContent = subtitle;
  if (location.hash !== `#${view}`) history.replaceState(null, "", `#${view}`);
  LOADERS[view]?.();
}

const LOADERS = {
  overview: loadOverview,
  analyze: loadAgentStrategies,
  screening: () => {},
  portfolio: loadPortfolio,
  alerts: loadAlerts,
  signals: loadSignals,
  backtest: () => {},
};

/* ---------------- Overview ---------------- */

async function loadSystemStatus() {
  try {
    const [info, health] = await Promise.all([api("/api/v1/system/info"), api("/api/v1/health")]);
    $("#model-pill").textContent = `${info.model} | ${info.news_source}`;
    $("#health-dot").className = "dot online";
    $("#health").textContent = `online | v${health.version}`;
    return { info, health };
  } catch (error) {
    $("#health-dot").className = "dot offline";
    $("#health").textContent = "offline";
    return null;
  }
}

async function loadOverview() {
  try {
    const status = await loadSystemStatus();
    const [history, signals, review, portfolio] = await Promise.all([
      api("/api/v1/analysis/history?limit=8"),
      api("/api/v1/signals"),
      api("/api/v1/market/review"),
      api("/api/v1/portfolio"),
    ]);
    const info = status?.info ?? { watchlist: [] };
    const health = status?.health ?? { analyses: 0 };

    $("#stat-analyses").textContent = health.analyses;
    $("#stat-signals").textContent = signals.counts.buy;
    $("#stat-portfolio").textContent = money(portfolio.totals.market_value);
    $("#stat-watchlist").textContent = info.watchlist.length;
    $("#watchlist-names").textContent = info.watchlist.join(", ");
    $("#watchlist-names").title = info.watchlist.join(", ");

    $("#review-date").textContent = review.date;
    $("#market-strip").innerHTML = review.indices
      .map(
        (item) => `<div class="index"><small>${esc(item.name)}</small><b>${money(item.price)}</b>
        <span class="${tone(item.change_pct)}">${signed(item.change_pct)}%</span></div>`
      )
      .join("");

    $("#latest-list").innerHTML = history.reports.length
      ? history.reports
          .map(
            (report) => `<div class="row-item">
              <div class="left"><strong>${esc(report.name)} <span class="muted">${esc(report.symbol)}</span></strong>
              <small>${esc(report.market)} | score ${report.score}/100 | ${esc(report.indicators?.trend || "")} | ${when(report.created_at)}</small></div>
              ${badge(report.action)}
            </div>`
          )
          .join("")
      : `<p class="muted">No reports yet. Run an analysis to fill the history.</p>`;

    $("#signals-mini").innerHTML = signals.signals.length
      ? signals.signals
          .slice(0, 6)
          .map(
            (item) => `<div class="row-item">
              <div class="left"><strong>${esc(item.name)} <span class="muted">${esc(item.symbol)}</span></strong>
              <small>confidence ${item.confidence}% | ${esc(item.trend)}</small></div>
              ${badge(item.action)}
            </div>`
          )
          .join("")
      : `<p class="muted">No signals yet.</p>`;
    $("#signal-count").textContent = `BUY ${signals.counts.buy} | HOLD ${signals.counts.hold} | SELL ${signals.counts.sell}`;
  } catch (error) {
    $("#health-dot").className = "dot offline";
    $("#health").textContent = "offline";
    toast(`Overview failed: ${error.message}`, "error");
  }
}

/* ---------------- Analysis ---------------- */

function listBlock(title, items) {
  if (!items || !items.length) return `<div><h4>${title}</h4><ul><li class="muted">None detected</li></ul></div>`;
  return `<div><h4>${title}</h4><ul>${items.map((item) => `<li>${esc(item)}</li>`).join("")}</ul></div>`;
}

function renderReport(report) {
  const ind = report.indicators || {};
  const levels = report.levels || {};
  const news = (report.news || [])
    .map((item) => `<li>${esc(item.title)} <span class="muted">(${esc(item.source)})</span></li>`)
    .join("");
  return `<article class="report">
    <div class="report-head">
      <div>
        <h3>${esc(report.name)} <span class="muted">(${esc(report.symbol)})</span></h3>
        <p class="meta">${esc(report.market)} | ${esc(report.currency)} | ${esc(report.model)} | ${when(report.created_at)}</p>
      </div>
      <div style="text-align:right">
        ${badge(report.action)}
        <p class="meta ${tone(report.change_pct)}">${money(report.price)} (${signed(report.change_pct)}%)</p>
      </div>
    </div>
    <div class="score-row">
      <div class="score">${report.score}<small>/100</small></div>
      <div class="score-bar"><i style="width:${Math.max(2, Math.min(100, report.score))}%"></i></div>
      <div class="muted small">${esc(report.stance)} | ${esc(ind.trend || "range")}</div>
    </div>
    <p class="summary">${esc(report.summary)}</p>
    <div class="levels">
      <div class="level"><small>Entry zone</small><b>${money(levels.buy_low)} - ${money(levels.buy_high)}</b></div>
      <div class="level"><small>Stop loss</small><b>${money(levels.stop_loss)}</b></div>
      <div class="level"><small>Target</small><b>${money(levels.target)}</b></div>
      <div class="level"><small>Support / Resistance</small><b>${money(ind.support)} / ${money(ind.resistance)}</b></div>
    </div>
    <div class="lists">
      ${listBlock("Risks", report.risks)}
      ${listBlock("Catalysts", report.catalysts)}
      ${listBlock("Checklist", report.checklist)}
    </div>
    <details>
      <summary>Indicators and news</summary>
      <div class="detail-body">
        <div><h4>Indicators</h4>
          <ul>
            <li>RSI(14): ${money(ind.rsi14)}</li>
            <li>SMA 5 / 20 / 60: ${money(ind.sma5)} / ${money(ind.sma20)} / ${money(ind.sma60)}</li>
            <li>MACD / signal: ${money(ind.macd)} / ${money(ind.macd_signal)}</li>
            <li>ATR(14): ${money(ind.atr14)} | momentum: ${signed(ind.momentum_20d ?? 0)}%</li>
          </ul>
        </div>
        <div><h4>News feed</h4><ul>${news || '<li class="muted">No news items.</li>'}</ul></div>
      </div>
    </details>
  </article>`;
}

$("#form-analysis").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const button = form.querySelector("button[type=submit]");
  const symbols = form.symbols.value.split(",").map((item) => item.trim()).filter(Boolean);
  const status = $("#analysis-status");
  button.disabled = true;
  status.textContent = "Running analysis pipeline...";
  const started = performance.now();
  try {
    const data = await api("/api/v1/analysis/run", {
      method: "POST",
      body: JSON.stringify({ symbols, use_news: form.use_news.checked, notify: form.notify.checked }),
    });
    $("#analysis-results").innerHTML = data.reports.map(renderReport).join("");
    const seconds = ((performance.now() - started) / 1000).toFixed(1);
    let note = `${data.reports.length} report(s) in ${seconds}s | provider ${data.provider} | ${data.model}`;
    if (data.notification) {
      note += ` | delivered: ${data.notification.delivered.join(", ") || "none"}`;
      if (data.notification.failed.length) note += ` | failed: ${data.notification.failed.join(", ")}`;
    }
    status.textContent = note;
    toast("Analysis finished.", "ok");
  } catch (error) {
    status.textContent = `Error: ${error.message}`;
    toast(error.message, "error");
  } finally {
    button.disabled = false;
  }
});

async function loadAgentStrategies() {
  try {
    const data = await api("/api/v1/agent/strategies");
    const select = $("#strategy-select");
    if (select.options.length) return;
    select.innerHTML = data.strategies
      .map((item) => `<option value="${esc(item.name)}">${esc(item.name)} - ${esc(item.description)}</option>`)
      .join("");
  } catch (error) {
    toast(`Strategies failed: ${error.message}`, "error");
  }
}

$("#form-agent").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const answer = $("#agent-answer");
  answer.textContent = "Thinking...";
  try {
    const data = await api("/api/v1/agent/ask", {
      method: "POST",
      body: JSON.stringify({ question: form.question.value, symbol: form.symbol.value.trim(), strategy: form.strategy.value }),
    });
    const strategy = data.strategy;
    answer.innerHTML = `<div>${esc(data.answer)}</div>
      ${strategy ? `<p class="muted small" style="margin:10px 0 0">Strategy signal: ${badge(strategy.signal)} ${esc(strategy.reason)}</p>` : ""}`;
  } catch (error) {
    answer.textContent = `Error: ${error.message}`;
  }
});

/* ---------------- Screening ---------------- */

$("#form-screening").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const body = $("#screening-table tbody");
  body.innerHTML = `<tr><td colspan="8" class="muted">Screening...</td></tr>`;
  try {
    const data = await api("/api/v1/screening/run", {
      method: "POST",
      body: JSON.stringify({
        markets: form.market.value ? [form.market.value] : null,
        min_score: Number(form.min_score.value),
        trend: form.trend.value || null,
        rsi_max: Number(form.rsi_max.value),
      }),
    });
    body.innerHTML = data.rows.length
      ? data.rows
          .map(
            (row) => `<tr>
              <td><strong>${esc(row.symbol)}</strong><br><span class="muted">${esc(row.name)}</span></td>
              <td>${esc(row.market)}</td>
              <td class="num">${money(row.price)}</td>
              <td class="num ${tone(row.change_pct)}">${signed(row.change_pct)}%</td>
              <td class="num">${row.score}</td>
              <td>${esc(row.trend)}</td>
              <td class="num">${money(row.rsi14)}</td>
              <td>${badge(row.action)}</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="8" class="muted">No stock matches these filters.</td></tr>`;
    toast(`${data.count} match(es) from ${data.universe} symbols.`, "ok");
  } catch (error) {
    body.innerHTML = `<tr><td colspan="8" class="muted">${esc(error.message)}</td></tr>`;
  }
});

/* ---------------- Portfolio ---------------- */

async function loadPortfolio() {
  try {
    const data = await api("/api/v1/portfolio");
    const { positions, totals } = data;
    $("#pf-cost").textContent = money(totals.cost);
    $("#pf-value").textContent = money(totals.market_value);
    $("#pf-pnl").textContent = money(totals.pnl);
    $("#pf-pnl").className = tone(totals.pnl);
    $("#pf-pnl-pct").textContent = `${signed(totals.pnl_pct)}%`;
    $("#pf-pnl-pct").className = tone(totals.pnl_pct);
    $("#portfolio-table tbody").innerHTML = positions.length
      ? positions
          .map(
            (row) => `<tr>
              <td><strong>${esc(row.symbol)}</strong><br><span class="muted">${esc(row.name)}</span></td>
              <td class="num">${money(row.quantity)}</td>
              <td class="num">${money(row.avg_cost)}</td>
              <td class="num">${money(row.price)}</td>
              <td class="num">${money(row.market_value)}</td>
              <td class="num ${tone(row.pnl)}">${money(row.pnl)}</td>
              <td class="num ${tone(row.pnl_pct)}">${signed(row.pnl_pct)}%</td>
              <td class="num"><button class="danger" data-holding="${row.id}">Remove</button></td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="8" class="muted">No holdings yet.</td></tr>`;
  } catch (error) {
    toast(`Portfolio failed: ${error.message}`, "error");
  }
}

$("#form-holding").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const error = $("#portfolio-error");
  error.textContent = "";
  try {
    await api("/api/v1/portfolio", {
      method: "POST",
      body: JSON.stringify({ symbol: form.symbol.value.trim(), quantity: Number(form.quantity.value), avg_cost: Number(form.avg_cost.value) }),
    });
    form.reset();
    form.quantity.value = 10;
    form.avg_cost.value = 150;
    await loadPortfolio();
    toast("Holding added.", "ok");
  } catch (err) {
    error.textContent = err.message;
  }
});

$("#portfolio-table").addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-holding]");
  if (!button) return;
  try {
    await api(`/api/v1/portfolio/${button.dataset.holding}`, { method: "DELETE" });
    await loadPortfolio();
    toast("Holding removed.", "ok");
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- Alerts ---------------- */

async function loadAlerts() {
  try {
    const data = await api("/api/v1/alerts");
    $("#alert-summary").textContent = `${data.count} rule(s)`;
    $("#alerts-table tbody").innerHTML = data.alerts.length
      ? data.alerts
          .map(
            (row) => `<tr>
              <td><strong>${esc(row.symbol)}</strong></td>
              <td>${esc(row.metric)} ${esc(row.operator)} ${money(row.threshold)}</td>
              <td>${esc(row.note) || '<span class="muted">-</span>'}</td>
              <td>${row.last_triggered ? when(row.last_triggered) : '<span class="muted">never</span>'}</td>
              <td class="num"><button class="danger" data-alert="${row.id}">Delete</button></td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">No alerts configured.</td></tr>`;
  } catch (error) {
    toast(`Alerts failed: ${error.message}`, "error");
  }
}

$("#form-alert").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  try {
    await api("/api/v1/alerts", {
      method: "POST",
      body: JSON.stringify({
        symbol: form.symbol.value.trim(),
        metric: form.metric.value,
        operator: form.operator.value,
        threshold: Number(form.threshold.value),
        note: form.note.value,
      }),
    });
    form.reset();
    form.threshold.value = 200;
    await loadAlerts();
    toast("Alert created.", "ok");
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#evaluate-alerts").addEventListener("click", async () => {
  try {
    const data = await api("/api/v1/alerts/evaluate", { method: "POST" });
    const text = data.triggered.length
      ? data.triggered.map((item) => `${item.symbol} ${item.metric} ${item.operator} ${money(item.threshold)} (now ${money(item.value)})`).join("; ")
      : "No alert is triggered.";
    toast(text, data.triggered.length ? "ok" : "ok");
    await loadAlerts();
  } catch (error) {
    toast(error.message, "error");
  }
});

$("#alerts-table").addEventListener("click", async (event) => {
  const button = event.target.closest("button[data-alert]");
  if (!button) return;
  try {
    await api(`/api/v1/alerts/${button.dataset.alert}`, { method: "DELETE" });
    await loadAlerts();
  } catch (error) {
    toast(error.message, "error");
  }
});

/* ---------------- Signals ---------------- */

async function loadSignals() {
  try {
    const data = await api("/api/v1/signals");
    $("#sig-buy").textContent = data.counts.buy;
    $("#sig-hold").textContent = data.counts.hold;
    $("#sig-sell").textContent = data.counts.sell;
    $("#sig-time").textContent = when(data.generated_at);
    $("#signals-table tbody").innerHTML = data.signals.length
      ? data.signals
          .map(
            (row) => `<tr>
              <td><strong>${esc(row.symbol)}</strong></td>
              <td>${esc(row.name)}</td>
              <td>${badge(row.action)}</td>
              <td class="num">${row.score}</td>
              <td class="num">${row.confidence}%</td>
              <td>${esc(row.trend)}</td>
              <td><span class="muted">${esc(row.source)}</span></td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="7" class="muted">Run an analysis to create signals.</td></tr>`;
  } catch (error) {
    toast(`Signals failed: ${error.message}`, "error");
  }
}

$("#refresh-signals").addEventListener("click", loadSignals);

/* ---------------- Backtest ---------------- */

function equityChart(points) {
  if (!points || points.length < 2) return `<p class="muted">Not enough equity points.</p>`;
  const width = 820, height = 240, pad = { left: 58, right: 18, top: 16, bottom: 28 };
  const values = points.map((point) => point.equity);
  const min = Math.min(...values), max = Math.max(...values);
  const span = max - min || Math.max(1, max * 0.02);
  const low = min - span * 0.08, high = max + span * 0.08;
  const x = (index) => pad.left + ((width - pad.left - pad.right) * index) / (points.length - 1);
  const y = (value) => pad.top + (height - pad.top - pad.bottom) * (1 - (value - low) / (high - low));
  const line = points.map((point, index) => `${index ? "L" : "M"}${x(index).toFixed(1)},${y(point.equity).toFixed(1)}`).join(" ");
  const area = `${line} L${x(points.length - 1).toFixed(1)},${height - pad.bottom} L${pad.left},${height - pad.bottom} Z`;
  const ticks = [0, 0.33, 0.66, 1].map((ratio) => {
    const value = low + (high - low) * ratio;
    const gy = y(value);
    return `<line x1="${pad.left}" y1="${gy}" x2="${width - pad.right}" y2="${gy}" stroke="#17233a" stroke-width="1"/>
      <text x="${pad.left - 10}" y="${gy + 4}" text-anchor="end" fill="#64748b" font-size="10">${money(value)}</text>`;
  }).join("");
  return `<svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Equity curve">
    <defs>
      <linearGradient id="eq" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#38bdf8" stop-opacity="0.35"/>
        <stop offset="100%" stop-color="#38bdf8" stop-opacity="0"/>
      </linearGradient>
    </defs>
    ${ticks}
    <path d="${area}" fill="url(#eq)"/>
    <path d="${line}" fill="none" stroke="#38bdf8" stroke-width="2" stroke-linejoin="round"/>
    <circle cx="${x(points.length - 1)}" cy="${y(points[points.length - 1].equity)}" r="3.5" fill="#38bdf8"/>
    <text x="${pad.left}" y="${height - 8}" fill="#64748b" font-size="10">${esc(points[0].date)}</text>
    <text x="${width - pad.right}" y="${height - 8}" text-anchor="end" fill="#64748b" font-size="10">${esc(points[points.length - 1].date)}</text>
  </svg>`;
}

$("#form-backtest").addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = event.currentTarget;
  const error = $("#backtest-error");
  error.textContent = "";
  try {
    const data = await api("/api/v1/backtest/run", {
      method: "POST",
      body: JSON.stringify({
        symbol: form.symbol.value.trim(),
        fast: Number(form.fast.value),
        slow: Number(form.slow.value),
        capital: Number(form.capital.value),
        days: Number(form.days.value),
      }),
    });
    const metrics = data.metrics;
    $("#backtest-title").textContent = `${data.name} (${data.symbol}) | SMA ${data.params.fast}/${data.params.slow}`;
    $("#backtest-metrics").innerHTML = [
      ["Total return", `${signed(metrics.total_return_pct)}%`, tone(metrics.total_return_pct)],
      ["Buy and hold", `${signed(metrics.buy_hold_pct)}%`, tone(metrics.buy_hold_pct)],
      ["Max drawdown", `${metrics.max_drawdown_pct.toFixed(2)}%`, "down"],
      ["Win rate", `${metrics.win_rate_pct.toFixed(1)}%`, ""],
      ["Trades", metrics.trade_count, ""],
    ]
      .map(
        ([label, value, klass]) => `<div class="stat"><small>${label}</small><strong class="${klass}">${value}</strong></div>`
      )
      .join("");
    $("#equity-chart").innerHTML = equityChart(data.equity_curve);
    $("#trade-count").textContent = `${metrics.trade_count} trade(s) | final equity ${money(metrics.final_equity)} ${data.currency}`;
    $("#trades-table tbody").innerHTML = data.trades.length
      ? data.trades
          .map(
            (trade) => `<tr>
              <td>${esc(trade.entry_date)}</td>
              <td>${esc(trade.exit_date)}${trade.open ? ' <span class="muted">(open)</span>' : ""}</td>
              <td class="num">${money(trade.entry)}</td>
              <td class="num">${money(trade.exit)}</td>
              <td class="num ${tone(trade.pnl_pct)}">${signed(trade.pnl_pct)}%</td>
            </tr>`
          )
          .join("")
      : `<tr><td colspan="5" class="muted">No trades in this window.</td></tr>`;
    toast("Backtest finished.", "ok");
  } catch (err) {
    error.textContent = err.message;
    toast(err.message, "error");
  }
});

/* ---------------- Boot ---------------- */

$$(".nav-item[data-view]").forEach((button) => {
  button.addEventListener("click", () => activateView(button.dataset.view));
});
$$("[data-reload]").forEach((button) => {
  button.addEventListener("click", () => LOADERS[button.dataset.reload]?.());
});
window.addEventListener("hashchange", () => activateView(location.hash.replace("#", "")));

const initial = location.hash.replace("#", "") || "overview";
activateView(initial);
loadSystemStatus();
loadAgentStrategies();
