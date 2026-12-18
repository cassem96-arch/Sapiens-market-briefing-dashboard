# Daily Market Briefing Dashboard

*Independent portfolio project built on public FRED market data.*

[Live interactive dashboard](https://cassem96-arch.github.io/Sapiens-market-briefing-dashboard/) · [One-page briefing memo](briefing_memo.md) · [All the numbers](RESULTS.md)

![Daily Market Briefing Dashboard](charts/00_dashboard.png)

I wanted a market briefing I could rerun from scratch, so I built one. It pulls six daily series from FRED (the S&P 500, Dow, Nasdaq Composite, VIX, the 10-year Treasury yield and the effective fed funds rate), lines them up on one trading calendar, and works out returns, drawdowns, volatility and a few rate measures. The data runs from January 2, 2024 to December 16, 2026, which is 743 trading days. What comes out the other end is the one-page image above, a short briefing memo, and an interactive page where you can pick your own date range.

## What I found

Over the whole stretch the S&P 500 gained 46.21%, the Nasdaq 56.21% and the Dow 27.13%. Most of that came in 2024 and 2025. 2026 has been close to flat so far: +1.88% for the S&P, -0.31% for the Dow and +0.89% for the Nasdaq through December 16.

The worst moment was April 8, 2025. The S&P 500 closed 18.90% below its previous high that day, the Dow 16.37% and the Nasdaq 24.32%, and the VIX hit 52.33. The next session the S&P jumped 9.52%. The S&P and the Nasdaq were both back at their old highs 55 trading days after the low. The Dow took longer, until August 22, 2025.

Volatility bunched up more than I expected. I split the trading days into thirds by VIX level, which put the cut points at 15.65 and 18.21. In the calm third, the S&P's annualized volatility was 8.87%. In the stressed third it was 22.89%, and the average daily return went from +0.215% on calm days to -0.205% on stressed ones.

Rates moved in opposite directions for most of the period. Fed funds started at 5.33%, dropped to 3.62%, and then went back up to 4.14% after two increases late in 2026. The 10-year Treasury yield started at 3.95% and peaked at 5.31% on October 5, 2026. It's 4.90% now. The gap between the 10-year and fed funds started at -1.38 points (inverted) and ended at +0.76, after 332 of the 743 days spent inverted.

Right now all three indices are below both their 20-day and 50-day moving averages. The S&P 500 is 10.81% under its October 6 high, and the VIX is at 23.77.

## How I built it

The calendar gave me the most trouble. Fed funds publishes seven days a week, weekends included, and the bond market shuts on Columbus Day and Veterans Day while stocks keep trading. Joining everything on date would pull weekend rows in from the fed funds file, so I built the calendar from the equity and VIX series and matched the rates onto it. Days where all three indices were blank are market holidays, and those get dropped. The Dow sometimes posts a day before the other series, so I also cut anything after the last date where all six series have a value (that was December 17, 2026 in this pull). On bond holidays the 10-year yield is blank even though stocks traded, so I carry the last published yield forward. That happened 7 times. Every dropped or filled row gets written to the cleaning log.

For trend I went with the 20-day and 50-day moving averages. Twenty trading days is roughly a month and fifty is roughly a quarter, and most people reading a briefing already know what a 20/50 crossover means. I start the data in September 2023 so the 50-day average is full by the first trading day of 2024.

A day counts as an unusual move when its absolute daily return is more than twice the standard deviation of the 20 trading days before it. The one-day shift matters: without it, a big move would widen the very threshold it's being compared against. I picked 2x because it's tight enough to skip ordinary choppy days and loose enough to catch the shocks. It flagged 51 S&P 500 days.

For volatility regimes I used VIX terciles instead of round numbers like 15 or 20. I didn't want to argue about where "stressed" starts, and letting the data set the cut points avoids that.

The SQL side runs in DuckDB against a small star schema: `fact_market_daily`, `dim_date` and `dim_index`, all in `output/powerbi/` if you want to load them into Power BI. There are nine queries in `sql/`. Matplotlib makes the charts, and `src/build_web.py` writes the interactive page in `docs/`, which GitHub Pages serves. There are 22 pytest checks covering the cleaning, the flag logic, return chaining, the SQL output and the HTML build.

## Charts

| File | What's in it |
|---|---|
| `charts/00_dashboard.png` | The one-page dashboard at the top of this page |
| `charts/01_indexed_performance.png` | All three indices rebased to 100 at the end of 2023, with the selloff and pullback shaded |
| `charts/02_drawdowns.png` | How far each index sat below its running high |
| `charts/03_volatility_vs_vix.png` | S&P 500 20-day realized volatility next to the VIX, shaded by tercile |
| `charts/04_rates_yield_curve.png` | Fed funds and the 10-year yield, plus the gap between them |
| `charts/05_monthly_returns_heatmap.png` | S&P 500 returns by month, with the yearly total |
| `charts/06_unusual_moves_calendar.png` | The 51 unusual S&P 500 days on a timeline, and flag counts by year |
| `charts/07_correlations.png` | Correlations between the indices, VIX changes and 10-year yield changes, plus 60-day rolling correlations |

## Where things live

```text
data/raw/             FRED CSV downloads, plus SOURCES.json with pull dates and checksums
data/processed/       cleaned wide table and daily metrics in long format
sql/                  9 DuckDB queries
output/powerbi/       star schema CSVs (fact_market_daily, dim_date, dim_index)
output/sql_results/   results of the 9 SQL queries
charts/               dashboard image and 7 charts
docs/index.html       interactive dashboard (served by GitHub Pages)
src/pipeline.py       cleaning, metrics, data-quality checks, SQL
src/charts.py         matplotlib charts
src/build_web.py      builds docs/index.html
src/report.py         writes briefing_memo.md and RESULTS.md
tests/                pytest checks
```

## Running it

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python src/pipeline.py
python src/report.py
pytest -v
```

The raw CSVs are already in the repo, so it runs offline. If one is missing, the pipeline downloads it from FRED. You can open `docs/index.html` straight from disk.

## What I'd do next

I'd like to add a few sector ETFs. The Nasdaq beat the Dow by a wide margin over these three years, and sector data would show whether that was a broad move or a handful of big tech names.

The 2-year Treasury yield would give a cleaner curve measure than the 10-year minus fed funds, and high-yield credit spreads would be a good second read on stress next to the VIX.

I also haven't automated refreshes yet. A weekly GitHub Action that pulls fresh FRED data, runs the tests and redeploys the page would be the obvious next step.

*This is a portfolio project, not investment advice.*
