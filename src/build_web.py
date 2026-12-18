"""Build the self-contained interactive HTML dashboard at docs/index.html.

Embeds the computed daily, monthly, regime, and correlation datasets directly as JSON
so GitHub Pages can serve a fast, interactive Plotly dashboard with zero backend.
"""
from __future__ import annotations

import json
from pathlib import Path
import pandas as pd


HTML_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width, initial-scale=1" />
<title>Daily Market Briefing Dashboard | Public FRED Data (2024-2026)</title>
<script src="https://cdn.plot.ly/plotly-2.35.2.min.js"></script>
<style>
  :root {
    --bg: #f8fafc;
    --card: #ffffff;
    --text: #0f172a;
    --muted: #475569;
    --light: #64748b;
    --border: #e2e8f0;
    --navy: #1b4965;
    --ochre: #c86d2d;
    --teal: #1f7a63;
    --crimson: #8b2635;
    --pos: #15803d;
    --neg: #b91c1c;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
    background: var(--bg);
    color: var(--text);
    line-height: 1.5;
  }
  .wrap { max-width: 1320px; margin: 0 auto; padding: 24px 20px 56px; }
  header {
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: flex-end;
    gap: 12px; padding-bottom: 16px; border-bottom: 2px solid var(--navy); margin-bottom: 20px;
  }
  .eyebrow {
    font-size: 12px; font-weight: 600; letter-spacing: 0.04em; text-transform: uppercase;
    color: var(--navy); margin-bottom: 4px;
  }
  h1 { margin: 0; font-size: 28px; letter-spacing: -0.02em; }
  .sub { margin: 4px 0 0; color: var(--muted); font-size: 14px; }
  .repo-link {
    font-size: 13px; font-weight: 600; color: var(--navy); text-decoration: none;
    border: 1px solid var(--border); background: var(--card); padding: 8px 14px; border-radius: 8px;
  }
  .repo-link:hover { background: #f1f5f9; }

  .controls {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px 16px; margin-bottom: 20px;
    display: flex; flex-wrap: wrap; gap: 14px; align-items: center; justify-content: space-between;
  }
  .btn-group { display: flex; flex-wrap: wrap; gap: 6px; }
  .range-btn {
    border: 1px solid var(--border); background: #fff; color: var(--muted);
    padding: 6px 12px; border-radius: 7px; font-size: 13px; font-weight: 600; cursor: pointer;
  }
  .range-btn.active, .range-btn:hover {
    background: var(--navy); color: #fff; border-color: var(--navy);
  }
  .date-inputs, .idx-toggles { display: flex; flex-wrap: wrap; gap: 10px; align-items: center; font-size: 13px; color: var(--muted); }
  .date-inputs input {
    border: 1px solid var(--border); border-radius: 6px; padding: 5px 8px; font-size: 13px; color: var(--text);
  }
  .idx-toggles label { display: inline-flex; align-items: center; gap: 5px; font-weight: 600; cursor: pointer; }

  .kpis {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 12px; margin-bottom: 20px;
  }
  .kpi {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 14px 16px; border-top: 3px solid var(--navy);
  }
  .kpi.djia { border-top-color: var(--ochre); }
  .kpi.nasdaq { border-top-color: var(--teal); }
  .kpi.vix { border-top-color: var(--crimson); }
  .kpi.rates { border-top-color: #475569; }
  .kpi-title { font-size: 12px; font-weight: 700; text-transform: uppercase; color: var(--light); letter-spacing: 0.03em; }
  .kpi-val { font-size: 24px; font-weight: 800; margin: 4px 0 2px; }
  .kpi-delta { font-size: 13px; font-weight: 700; }
  .pos { color: var(--pos); }
  .neg { color: var(--neg); }
  .kpi-meta { margin-top: 8px; font-size: 12px; color: var(--muted); display: flex; justify-content: space-between; }

  .briefing {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
    gap: 14px; margin-bottom: 22px;
  }
  .brief-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 16px 18px;
  }
  .brief-card h3 { margin: 0 0 8px; font-size: 15px; color: var(--navy); }
  .brief-card p { margin: 0; font-size: 13.8px; color: var(--muted); }

  .grid-2 {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(520px, 1fr));
    gap: 16px; margin-bottom: 16px;
  }
  .chart-card {
    background: var(--card); border: 1px solid var(--border); border-radius: 12px;
    padding: 16px 16px 10px; margin-bottom: 16px;
  }
  .grid-2 .chart-card { margin-bottom: 0; }
  .chart-title { margin: 0 0 2px; font-size: 16px; font-weight: 700; }
  .chart-sub { margin: 0 0 8px; font-size: 12.8px; color: var(--light); }
  .plot { width: 100%; height: 370px; }
  .plot-tall { width: 100%; height: 420px; }
  .plot-short { width: 100%; height: 300px; }

  table {
    width: 100%; border-collapse: collapse; font-size: 13.5px; margin-top: 8px;
  }
  th, td { padding: 9px 10px; border-bottom: 1px solid var(--border); text-align: right; }
  th:first-child, td:first-child, th:nth-child(2), td:nth-child(2) { text-align: left; }
  th { font-size: 12px; text-transform: uppercase; letter-spacing: 0.03em; color: var(--light); background: #f8fafc; }

  footer {
    margin-top: 28px; padding-top: 16px; border-top: 1px solid var(--border);
    font-size: 12.5px; color: var(--light); display: flex; flex-wrap: wrap; justify-content: space-between; gap: 10px;
  }
  @media (max-width: 640px) {
    .grid-2 { grid-template-columns: 1fr; }
    .plot { height: 320px; }
  }
</style>
</head>
<body>
<div class="wrap">
  <header>
    <div>
      <div class="eyebrow">Independent portfolio project built on public FRED market data</div>
      <h1>Daily Market Briefing Dashboard</h1>
      <p class="sub">U.S. Equities (S&amp;P 500, Dow Jones, Nasdaq), VIX Volatility &amp; Treasury Rates &middot; Jan 2, 2024 - Dec 16, 2026 (743 trading days)</p>
    </div>
    <a class="repo-link" href="https://github.com/cassem96-arch/Sapiens-market-briefing-dashboard" target="_blank" rel="noopener">View GitHub Repo &rarr;</a>
  </header>

  <section class="controls">
    <div class="btn-group" id="rangeButtons">
      <button class="range-btn active" data-start="2024-01-02" data-end="2026-12-16">Full Window</button>
      <button class="range-btn" data-start="2024-01-02" data-end="2024-12-31">2024</button>
      <button class="range-btn" data-start="2025-01-02" data-end="2025-12-31">2025</button>
      <button class="range-btn" data-start="2026-01-02" data-end="2026-12-16">2026 YTD</button>
      <button class="range-btn" data-start="2025-02-19" data-end="2025-06-30">Apr 2025 Shock</button>
      <button class="range-btn" data-start="2026-10-01" data-end="2026-12-16">Q4 2026 Pullback</button>
    </div>
    <div class="date-inputs">
      <label>From <input type="date" id="startDate" value="2024-01-02" min="2024-01-02" max="2026-12-16" /></label>
      <label>To <input type="date" id="endDate" value="2026-12-16" min="2024-01-02" max="2026-12-16" /></label>
    </div>
    <div class="idx-toggles">
      <label style="color:var(--navy)"><input type="checkbox" id="chkSP500" checked /> S&amp;P 500</label>
      <label style="color:var(--ochre)"><input type="checkbox" id="chkDJIA" checked /> Dow</label>
      <label style="color:var(--teal)"><input type="checkbox" id="chkNASDAQCOM" checked /> Nasdaq</label>
    </div>
  </section>

  <section class="kpis" id="kpiStrip"></section>

  <section class="briefing">
    <div class="brief-card">
      <h3>What Happened</h3>
      <p>Over the three-year window, U.S. equities posted strong cumulative gains (S&amp;P 500 +46.21%, Nasdaq +56.21%, Dow +27.13%), but the path was uneven. A sharp selloff bottomed on April 8, 2025 (S&amp;P -18.90%, VIX 52.33), followed by a 55-trading-day recovery to new highs. After peaking in October 2026, all three indices pulled back into year-end.</p>
    </div>
    <div class="brief-card">
      <h3>Why It Matters</h3>
      <p>Volatility and interest rates did not move in a straight line. When VIX sat in the stressed top tercile (&gt; 18.21), S&amp;P 500 realized volatility more than doubled to 22.89% and average daily returns turned negative (-0.205%). Meanwhile, the 10-year Treasury climbed from 3.95% to a 5.31% peak in Oct 2026 even as Fed Funds first dropped from 5.33% to 3.62% and then ticked back up to 4.14%.</p>
    </div>
    <div class="brief-card">
      <h3>What to Watch</h3>
      <p>As of December 16, 2026, all three indices trade below both their 20-day and 50-day moving averages, and VIX sits at 23.77. Key stabilization signals are a reclaim of the 20-day averages, a sustained VIX move back below 18.21, and whether the 10-year yield eases off the 4.90%-5.30% zone.</p>
    </div>
  </section>

  <div class="chart-card">
    <h2 class="chart-title">Indexed Performance (Start of Selected Window = 100)</h2>
    <p class="chart-sub">Rebases automatically to the trading day before your selected start date. Hover for exact close levels.</p>
    <div id="chartPerf" class="plot-tall"></div>
  </div>

  <div class="grid-2">
    <div class="chart-card">
      <h2 class="chart-title">Drawdown From Running Peak (%)</h2>
      <p class="chart-sub">Distance below the highest close reached up to each date.</p>
      <div id="chartDD" class="plot"></div>
    </div>
    <div class="chart-card">
      <h2 class="chart-title">Realized Volatility vs. VIX</h2>
      <p class="chart-sub">S&amp;P 500 20-day annualized realized volatility against CBOE VIX close.</p>
      <div id="chartVol" class="plot"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="chart-card">
      <h2 class="chart-title">Interest Rates &amp; 10Y-Fed Funds Spread</h2>
      <p class="chart-sub">Effective Fed Funds, 10-Year Treasury yield, and the yield spread (right axis, pp).</p>
      <div id="chartRates" class="plot"></div>
    </div>
    <div class="chart-card">
      <h2 class="chart-title">Unusual S&amp;P 500 Move Days</h2>
      <p class="chart-sub">Sessions where |daily return| exceeded 2x the prior 20-day standard deviation (no look-ahead).</p>
      <div id="chartFlags" class="plot"></div>
    </div>
  </div>

  <div class="grid-2">
    <div class="chart-card">
      <h2 class="chart-title">S&amp;P 500 Monthly Returns Heatmap (%)</h2>
      <p class="chart-sub">Full 3-year monthly calendar (2024-2026); Dec 2026 is month-to-date through Dec 16.</p>
      <div id="chartHeatmap" class="plot-short"></div>
    </div>
    <div class="chart-card">
      <h2 class="chart-title">Cross-Asset Daily Correlation Matrix</h2>
      <p class="chart-sub">Full-window correlation of daily equity returns with daily VIX and 10Y yield changes.</p>
      <div id="chartCorr" class="plot-short"></div>
    </div>
  </div>

  <div class="chart-card" style="margin-top:16px;">
    <h2 class="chart-title">Market Regimes Across 2024-2026</h2>
    <p class="chart-sub">Four distinct phases defined by major turning points in the S&amp;P 500 and policy rates.</p>
    <div style="overflow-x:auto;">
      <table id="regimeTable">
        <thead>
          <tr>
            <th>Regime</th>
            <th>Window</th>
            <th>Days</th>
            <th>S&amp;P 500</th>
            <th>Dow</th>
            <th>Nasdaq</th>
            <th>Avg VIX</th>
            <th>Max VIX</th>
            <th>S&amp;P Flags</th>
            <th>10Y Yield</th>
          </tr>
        </thead>
        <tbody></tbody>
      </table>
    </div>
  </div>

  <footer>
    <div>Source: Federal Reserve Bank of St. Louis (FRED) - SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF. Not investment advice.</div>
    <div id="dqBadge"></div>
  </footer>
</div>

<script>
const D = __DATA_JSON__;
const COLORS = { SP500: "#1b4965", DJIA: "#c86d2d", NASDAQCOM: "#1f7a63" };
const NAMES = { SP500: "S&P 500", DJIA: "Dow Jones", NASDAQCOM: "Nasdaq Composite" };
const PLOT_CFG = { responsive: true, displayModeBar: false };

function fmtSigned(v, suffix) {
  suffix = suffix === undefined ? "%" : suffix;
  return (v >= 0 ? "+" : "") + v.toFixed(2) + suffix;
}

function getSlice() {
  const s = document.getElementById("startDate").value;
  const e = document.getElementById("endDate").value;
  let i0 = D.dates.findIndex(function(d) { return d >= s; });
  let i1 = D.dates.length - 1;
  for (let i = D.dates.length - 1; i >= 0; i--) {
    if (D.dates[i] <= e) { i1 = i; break; }
  }
  if (i0 < 0 || i0 > i1) { i0 = 0; i1 = D.dates.length - 1; }
  return [i0, i1];
}

function activeIndices() {
  return ["SP500", "DJIA", "NASDAQCOM"].filter(function(id) {
    return document.getElementById("chk" + id).checked;
  });
}

function renderKPIs(i0, i1) {
  const n = i1 - i0 + 1;
  const cards = [];
  const list = [["SP500", ""], ["DJIA", "djia"], ["NASDAQCOM", "nasdaq"]];
  for (let k = 0; k < list.length; k++) {
    const id = list[k][0], cls = list[k][1];
    const idx = D.indices[id];
    const base = i0 === 0 ? idx.prev_close : idx.close[i0 - 1];
    const endC = idx.close[i1];
    const ret = (endC / base - 1) * 100;
    const rets = idx.ret.slice(i0, i1 + 1);
    const mean = rets.reduce(function(a, b) { return a + b; }, 0) / rets.length;
    const variance = rets.length > 1
      ? rets.reduce(function(a, b) { return a + Math.pow(b - mean, 2); }, 0) / (rets.length - 1)
      : 0;
    const annVol = Math.sqrt(variance) * Math.sqrt(252);
    const minDD = Math.min.apply(null, idx.dd.slice(i0, i1 + 1));
    const flags = idx.flag.slice(i0, i1 + 1).reduce(function(a, b) { return a + b; }, 0);
    cards.push(
      '<div class="kpi ' + cls + '">' +
      '<div class="kpi-title">' + NAMES[id] + '</div>' +
      '<div class="kpi-val">' + endC.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 }) + '</div>' +
      '<div class="kpi-delta ' + (ret >= 0 ? "pos" : "neg") + '">' + fmtSigned(ret) + ' <span style="font-weight:500;color:var(--light)">(' + n + 'd)</span></div>' +
      '<div class="kpi-meta"><span>Max DD ' + minDD.toFixed(1) + '%</span><span>Vol ' + annVol.toFixed(1) + '%</span><span>' + flags + ' flags</span></div>' +
      '</div>'
    );
  }
  const vixS = D.vix.slice(i0, i1 + 1);
  const vixAvg = vixS.reduce(function(a, b) { return a + b; }, 0) / vixS.length;
  const vixMax = Math.max.apply(null, vixS);
  const vixEnd = vixS[vixS.length - 1];
  const vixLabel = vixEnd > D.cuts.medium_high_cut ? "High stress regime" : (vixEnd <= D.cuts.low_medium_cut ? "Calm regime" : "Medium regime");
  const vixColor = vixEnd > D.cuts.medium_high_cut ? "var(--neg)" : "var(--muted)";
  cards.push(
    '<div class="kpi vix">' +
    '<div class="kpi-title">VIX Volatility</div>' +
    '<div class="kpi-val">' + vixEnd.toFixed(2) + '</div>' +
    '<div class="kpi-delta" style="color:' + vixColor + '">' + vixLabel + '</div>' +
    '<div class="kpi-meta"><span>Avg ' + vixAvg.toFixed(2) + '</span><span>Peak ' + vixMax.toFixed(2) + '</span></div>' +
    '</div>'
  );
  const t0 = D.ust10y[i0], t1 = D.ust10y[i1];
  const f0 = D.dff[i0], f1 = D.dff[i1];
  const spEnd = D.spread[i1];
  cards.push(
    '<div class="kpi rates">' +
    '<div class="kpi-title">10Y Treasury / Fed Funds</div>' +
    '<div class="kpi-val">' + t1.toFixed(2) + '% <span style="font-size:15px;color:var(--light)">/ ' + f1.toFixed(2) + '%</span></div>' +
    '<div class="kpi-delta" style="color:var(--muted)">10Y ' + fmtSigned(t1 - t0, " pp") + ' &middot; DFF ' + fmtSigned(f1 - f0, " pp") + '</div>' +
    '<div class="kpi-meta"><span>10Y-DFF ' + fmtSigned(spEnd, " pp") + '</span><span>' + (spEnd < 0 ? "Inverted" : "Normal") + '</span></div>' +
    '</div>'
  );
  document.getElementById("kpiStrip").innerHTML = cards.join("");
}

function renderDynamicCharts(i0, i1) {
  const dates = D.dates.slice(i0, i1 + 1);
  const active = activeIndices();
  const baseLayout = {
    margin: { l: 48, r: 20, t: 10, b: 36 },
    paper_bgcolor: "rgba(0,0,0,0)",
    plot_bgcolor: "#ffffff",
    hovermode: "x unified",
    legend: { orientation: "h", y: 1.09, x: 0 },
    xaxis: { gridcolor: "#f1f5f9" },
    yaxis: { gridcolor: "#f1f5f9" }
  };

  const perfTraces = active.map(function(id) {
    const idx = D.indices[id];
    const base = i0 === 0 ? idx.prev_close : idx.close[i0 - 1];
    const y = idx.close.slice(i0, i1 + 1).map(function(c) { return Number((c / base * 100).toFixed(2)); });
    return {
      x: dates, y: y, name: NAMES[id], type: "scatter", mode: "lines",
      line: { color: COLORS[id], width: 2.2 },
      hovertemplate: "%{y:.2f}<extra>" + NAMES[id] + "</extra>"
    };
  });
  Plotly.react("chartPerf", perfTraces, Object.assign({}, baseLayout, {
    yaxis: { gridcolor: "#f1f5f9", title: "Index (start = 100)" },
    shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: 100, y1: 100, line: { color: "#94a3b8", width: 1, dash: "dot" } }]
  }), PLOT_CFG);

  const ddTraces = active.map(function(id) {
    return {
      x: dates, y: D.indices[id].dd.slice(i0, i1 + 1), name: NAMES[id],
      type: "scatter", mode: "lines", fill: "tozeroy",
      line: { color: COLORS[id], width: 1.6 },
      hovertemplate: "%{y:.2f}%<extra>" + NAMES[id] + "</extra>"
    };
  });
  Plotly.react("chartDD", ddTraces, Object.assign({}, baseLayout, {
    yaxis: { gridcolor: "#f1f5f9", title: "% from peak" }
  }), PLOT_CFG);

  Plotly.react("chartVol", [
    { x: dates, y: D.indices.SP500.vol20.slice(i0, i1 + 1), name: "S&P 500 20d Realized Vol (%)", type: "scatter", mode: "lines", line: { color: "#1b4965", width: 2 } },
    { x: dates, y: D.vix.slice(i0, i1 + 1), name: "VIX Close", type: "scatter", mode: "lines", line: { color: "#8b2635", width: 1.6 } }
  ], Object.assign({}, baseLayout, {
    yaxis: { gridcolor: "#f1f5f9", title: "Vol / VIX" },
    shapes: [{ type: "line", xref: "paper", x0: 0, x1: 1, y0: D.cuts.medium_high_cut, y1: D.cuts.medium_high_cut, line: { color: "#b91c1c", width: 1, dash: "dash" } }]
  }), PLOT_CFG);

  Plotly.react("chartRates", [
    { x: dates, y: D.dff.slice(i0, i1 + 1), name: "Fed Funds (%)", type: "scatter", mode: "lines", line: { color: "#1b4965", width: 2, shape: "hv" } },
    { x: dates, y: D.ust10y.slice(i0, i1 + 1), name: "10Y Treasury (%)", type: "scatter", mode: "lines", line: { color: "#c86d2d", width: 1.8 } },
    { x: dates, y: D.spread.slice(i0, i1 + 1), name: "10Y - Fed Funds (pp)", type: "scatter", mode: "lines", yaxis: "y2", fill: "tozeroy", line: { color: "#1f7a63", width: 1.1 }, opacity: 0.35 }
  ], Object.assign({}, baseLayout, {
    margin: { l: 48, r: 48, t: 10, b: 36 },
    yaxis: { gridcolor: "#f1f5f9", title: "Yield (%)" },
    yaxis2: { title: "Spread (pp)", overlaying: "y", side: "right", showgrid: false, zeroline: true, zerolinecolor: "#94a3b8" }
  }), PLOT_CFG);

  const fx = [], fy = [], fc = [];
  for (let i = i0; i <= i1; i++) {
    if (D.indices.SP500.flag[i] === 1) {
      fx.push(D.dates[i]);
      const r = D.indices.SP500.ret[i];
      fy.push(Number(r.toFixed(2)));
      fc.push(r >= 0 ? "#15803d" : "#b91c1c");
    }
  }
  Plotly.react("chartFlags", [{
    x: fx, y: fy, type: "bar", marker: { color: fc },
    hovertemplate: "%{x}<br>Return: %{y:+.2f}%<extra>Unusual Move</extra>"
  }], Object.assign({}, baseLayout, {
    showlegend: false,
    yaxis: { gridcolor: "#f1f5f9", title: "Daily return (%)" }
  }), PLOT_CFG);
}

function renderStaticVisuals() {
  const textZ = D.heatmap.z.map(function(row) {
    return row.map(function(v) { return v === null ? "" : (v >= 0 ? "+" : "") + v.toFixed(1) + "%"; });
  });
  Plotly.newPlot("chartHeatmap", [{
    x: D.heatmap.months, y: D.heatmap.years, z: D.heatmap.z,
    text: textZ, texttemplate: "%{text}", textfont: { size: 11 },
    type: "heatmap", colorscale: "RdYlGn", zmid: 0, showscale: false,
    hovertemplate: "%{y} %{x}: %{z:+.2f}%<extra></extra>"
  }], {
    margin: { l: 48, r: 12, t: 10, b: 32 },
    paper_bgcolor: "rgba(0,0,0,0)",
    yaxis: { autorange: "reversed" }
  }, PLOT_CFG);

  const corrTxt = D.corr.z.map(function(row) {
    return row.map(function(v) { return (v >= 0 ? "+" : "") + v.toFixed(2); });
  });
  Plotly.newPlot("chartCorr", [{
    x: D.corr.labels, y: D.corr.labels, z: D.corr.z,
    text: corrTxt, texttemplate: "%{text}", textfont: { size: 11 },
    type: "heatmap", colorscale: "RdBu", reversescale: true, zmin: -1, zmax: 1, showscale: false,
    hovertemplate: "%{y} vs %{x}: %{z:+.3f}<extra></extra>"
  }], {
    margin: { l: 78, r: 12, t: 10, b: 56 },
    paper_bgcolor: "rgba(0,0,0,0)",
    yaxis: { autorange: "reversed" }
  }, PLOT_CFG);

  const tbody = document.querySelector("#regimeTable tbody");
  tbody.innerHTML = D.regimes.map(function(r) {
    return '<tr>' +
      '<td><strong>' + r.regime + '</strong></td>' +
      '<td>' + r.start_date + ' &rarr; ' + r.end_date + '</td>' +
      '<td>' + r.trading_days + '</td>' +
      '<td class="' + (r.sp500_return_pct >= 0 ? "pos" : "neg") + '"><strong>' + fmtSigned(r.sp500_return_pct) + '</strong></td>' +
      '<td class="' + (r.djia_return_pct >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.djia_return_pct) + '</td>' +
      '<td class="' + (r.nasdaq_return_pct >= 0 ? "pos" : "neg") + '">' + fmtSigned(r.nasdaq_return_pct) + '</td>' +
      '<td>' + r.avg_vix.toFixed(2) + '</td>' +
      '<td>' + r.max_vix.toFixed(2) + '</td>' +
      '<td>' + r.sp500_unusual_flags + '</td>' +
      '<td>' + r.ust10y_start.toFixed(2) + '% &rarr; ' + r.ust10y_end.toFixed(2) + '%</td>' +
      '</tr>';
  }).join("");

  document.getElementById("dqBadge").textContent =
    "Data quality checks: " + D.dq.passed_checks + "/" + D.dq.total_checks + " passed | 0 missing values after rate fill";
}

function refresh() {
  const sl = getSlice();
  renderKPIs(sl[0], sl[1]);
  renderDynamicCharts(sl[0], sl[1]);
}

document.querySelectorAll(".range-btn").forEach(function(btn) {
  btn.addEventListener("click", function() {
    document.querySelectorAll(".range-btn").forEach(function(b) { b.classList.remove("active"); });
    btn.classList.add("active");
    document.getElementById("startDate").value = btn.dataset.start;
    document.getElementById("endDate").value = btn.dataset.end;
    refresh();
  });
});

["startDate", "endDate", "chkSP500", "chkDJIA", "chkNASDAQCOM"].forEach(function(id) {
  document.getElementById(id).addEventListener("change", function() {
    if (id === "startDate" || id === "endDate") {
      document.querySelectorAll(".range-btn").forEach(function(b) { b.classList.remove("active"); });
    }
    refresh();
  });
});

renderStaticVisuals();
refresh();
</script>
</body>
</html>
"""


def build_dashboard_html(
    long: pd.DataFrame,
    cleaned: pd.DataFrame,
    monthly: pd.DataFrame,
    regimes_periods: pd.DataFrame,
    corr: pd.DataFrame,
    cuts: dict,
    dq: dict,
    out_path: Path,
    start_str: str = "2024-01-01",
) -> Path:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    w = cleaned.loc[cleaned.index >= start_str].copy()
    w["spread"] = (w["DGS10"] - w["DFF"]).round(2)

    dates = [d.strftime("%Y-%m-%d") for d in w.index]
    sp = long[long["index_id"] == "SP500"].sort_values("date")
    dj = long[long["index_id"] == "DJIA"].sort_values("date")
    nq = long[long["index_id"] == "NASDAQCOM"].sort_values("date")

    def pack_idx(df: pd.DataFrame) -> dict:
        prev_close = float(df["close"].iloc[0] / (1.0 + df["daily_return"].iloc[0]))
        return {
            "prev_close": round(prev_close, 2),
            "close": [round(float(x), 2) for x in df["close"]],
            "ret": [round(float(x) * 100.0, 4) for x in df["daily_return"]],
            "dd": [round(float(x) * 100.0, 2) for x in df["drawdown"]],
            "vol20": [round(float(x) * 100.0, 2) for x in df["vol20_annualized"]],
            "ma20": [round(float(x), 2) for x in df["ma20"]],
            "ma50": [round(float(x), 2) for x in df["ma50"]],
            "flag": [int(x) for x in df["unusual_move"]],
        }

    sp_m = monthly[monthly["index_id"] == "SP500"].copy()
    piv = sp_m.pivot(index="year", columns="month", values="month_return_pct").reindex(columns=range(1, 13))
    heatmap = {
        "years": [str(y) for y in piv.index],
        "months": ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"],
        "z": [[None if pd.isna(v) else round(float(v), 2) for v in row] for row in piv.values],
    }

    payload = {
        "dates": dates,
        "indices": {
            "SP500": pack_idx(sp),
            "DJIA": pack_idx(dj),
            "NASDAQCOM": pack_idx(nq),
        },
        "vix": [round(float(x), 2) for x in sp["vix_close"]],
        "ust10y": [round(float(x), 2) for x in w["DGS10"]],
        "dff": [round(float(x), 2) for x in w["DFF"]],
        "spread": [round(float(x), 2) for x in w["spread"]],
        "cuts": cuts,
        "heatmap": heatmap,
        "corr": {
            "labels": ["S&P 500", "Dow Jones", "Nasdaq", "VIX chg", "10Y chg"],
            "z": [[round(float(v), 3) for v in row] for row in corr.values],
        },
        "regimes": regimes_periods.to_dict(orient="records"),
        "dq": dq,
    }

    html = HTML_TEMPLATE.replace("__DATA_JSON__", json.dumps(payload, separators=(",", ":")))
    out_path.write_text(html, encoding="utf-8")
    return out_path
