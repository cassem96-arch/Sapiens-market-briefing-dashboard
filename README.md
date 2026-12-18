# Daily Market Briefing Dashboard

*Independent portfolio project built on public FRED market data.*

**[Open the Live Interactive Dashboard](https://cassem96-arch.github.io/Sapiens-market-briefing-dashboard/)** · **[Read the One-Page Executive Briefing](briefing_memo.md)** · **[Full Audit Trail & Numbers](RESULTS.md)**

![Daily Market Briefing Dashboard](charts/00_dashboard.png)

## Why I built this

Most market recap decks paste screenshots from Yahoo Finance and call it a day. I wanted a repeatable briefing pipeline that pulls raw public data from FRED, cleans the trading calendar properly, computes risk and regime metrics without look-ahead bias, and outputs three things a decision-maker can actually use: a one-page executive memo, an interactive web dashboard, and a star schema ready for Power BI or SQL.

Everything here runs on real daily FRED data from **January 2, 2024 through December 16, 2026** (743 trading days) across six series: S&P 500 (`SP500`), Dow Jones Industrial Average (`DJIA`), Nasdaq Composite (`NASDAQCOM`), VIX (`VIXCLS`), 10-Year Treasury (`DGS10`), and Effective Federal Funds Rate (`DFF`).

## Headline findings

- **Strong three-year gains, flat 2026:** From the end of 2023 through December 16, 2026, the S&P 500 gained **+46.21%**, the Nasdaq **+56.21%**, and the Dow **+27.13%**. Most of those gains arrived in 2024 and 2025. Year-to-date 2026 is roughly flat across all three benchmarks (S&P +1.88%, Dow -0.31%, Nasdaq +0.89%).
- **One major shock, fast recovery:** The deepest drawdown hit on **April 8, 2025**, when the S&P 500 sat **-18.90%** below its prior high (Dow -16.37%, Nasdaq -24.32%) and the VIX reached **52.33**. The S&P 500 rebounded +9.52% the next session and reclaimed its prior peak 55 trading days later.
- **Volatility clusters sharply:** Splitting the 743 trading days into data-driven VIX terciles (cuts at **15.65** and **18.21**) shows S&P 500 annualized volatility jumping from **8.87%** in calm markets to **22.89%** in stressed markets, while average daily returns flip from **+0.215%** to **-0.205%**.
- **Rates moved in two directions:** Fed Funds dropped from **5.33%** to a cycle low of **3.62%** before two late-2026 hikes brought it to **4.14%**. Meanwhile, the 10-year Treasury climbed from **3.95%** to a peak of **5.31%** on October 5, 2026 and sits at **4.90%**, leaving the 10Y-minus-Fed-Funds spread at **+0.76 pp** after spending 332 days inverted.
- **Q4 2026 pullback:** All three indices sit below their 20-day and 50-day moving averages as of December 16, 2026, with the S&P 500 **-10.81%** off its October peak and VIX elevated at **23.77**.

## How I built it

1. **Calendar alignment and cleaning (`src/pipeline.py`):** Equity indices, VIX, and Treasury yields do not share the exact same calendar. Fed Funds publishes seven days a week, and bond markets close on Columbus Day and Veterans Day when equity markets stay open. I built the master calendar from the equity/VIX series, dropped market holidays, trimmed trailing partial rows so all six series end on the same date, and forward-filled bond-holiday yields while logging every single row touched.
2. **No-lookahead anomaly detection:** Unusual-move days are flagged when `|daily return| > 2 x prior 20-day standard deviation`, shifted by one trading day so today's shock never contaminates today's threshold. I also included a 2023 warm-up window so 50-day moving averages and 60-day rolling correlations are full on the first trading day of 2024.
3. **Analytics layer (DuckDB + Power BI):** The pipeline writes a clean star schema (`fact_market_daily.csv`, `dim_date.csv`, `dim_index.csv`) and runs 9 DuckDB SQL queries (`sql/q1_*.sql` through `sql/q9_*.sql`) covering annual returns, monthly returns, drawdowns, volatility regimes, unusual-move clustering, and yield-curve state.
4. **Visuals and interactive web briefing (`src/charts.py`, `src/build_web.py`):** Matplotlib generates the print-ready hero dashboard and 7 standalone charts. A separate builder embeds the computed JSON into `docs/index.html` using Plotly.js so anyone can filter date ranges, toggle indices, and watch the KPI cards recalculate in the browser.
5. **Automated verification (`tests/test_pipeline.py`):** 22 pytest checks verify raw data integrity, holiday removal, no-lookahead thresholds, return chaining across months and years, star-schema keys, SQL reconciliation, and the generated HTML.

## Chart gallery

| Chart | What it shows |
|---|---|
| `charts/00_dashboard.png` | One-page executive KPI dashboard and headline readout |
| `charts/01_indexed_performance.png` | Indexed growth of $100 with regime shading and event callouts |
| `charts/02_drawdowns.png` | Underwater drawdown curves with recovery-time context |
| `charts/03_volatility_vs_vix.png` | 20-day realized volatility vs. VIX across data-driven tercile regimes |
| `charts/04_rates_yield_curve.png` | Fed Funds vs. 10-Year Treasury and the 10Y-Fed Funds spread |
| `charts/05_monthly_returns_heatmap.png` | S&P 500 3-year monthly returns calendar with annual totals |
| `charts/06_unusual_moves_calendar.png` | Timeline of all 51 unusual S&P 500 sessions plus annual index counts |
| `charts/07_correlations.png` | Full-period cross-asset correlation matrix and 60-day rolling correlations |

## Repository layout

```text
data/raw/             Raw FRED CSV snapshots + SOURCES.json provenance log
data/processed/       Cleaned wide table and long-format daily metrics
sql/                  9 DuckDB SQL queries against the star schema
output/powerbi/       Star schema CSVs (fact_market_daily, dim_date, dim_index)
output/sql_results/   Exported CSV results for all 9 SQL queries
charts/               Executive hero dashboard and 7 standalone PNG charts
docs/index.html       Self-contained interactive Plotly dashboard (GitHub Pages)
src/pipeline.py       End-to-end ETL, metrics, data quality checks, and SQL runner
src/charts.py         Publication-style Matplotlib charts
src/build_web.py      Interactive HTML dashboard generator
src/report.py         Auto-generates briefing_memo.md and RESULTS.md
tests/                22 pytest checks
```

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/pipeline.py
python src/report.py
pytest -v
```

Open `docs/index.html` in any browser to explore the interactive dashboard locally.

## What I'd do next

- Add sector ETFs (technology, financials, energy, utilities) so the briefing can separate narrow mega-cap rallies from broad market moves.
- Pull 2-year Treasury (`DGS2`) and high-yield credit spreads (`BAMLH0A0HYM2`) to track credit stress alongside equity volatility.
- Schedule a GitHub Action to refresh the FRED CSVs, re-run pytest, and redeploy GitHub Pages automatically each Friday after market close.

*This project is for portfolio demonstration only and is not investment advice.*
