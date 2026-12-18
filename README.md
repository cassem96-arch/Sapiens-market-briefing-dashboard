# Daily Market Briefing Dashboard

> **Independent portfolio project recreating the type of market-briefing work I did as a remote data analyst at Sapien; uses public data, not Sapien client data.**
>
> Portfolio reconstruction of the type of daily index analysis and client briefings I did at Sapien, built on public FRED data; not Sapien's proprietary data.

![Dashboard](charts/00_dashboard.png)

## What this project does

Every trading day, an analyst briefing has to answer the same questions: where did the major indices close, how far are they from their recent trend, how much risk is in the market, and were there any unusual moves worth flagging? This project rebuilds that workflow end to end on public data:

1. **Extract**: daily closes for the S&P 500, Dow Jones Industrial Average, Nasdaq Composite and VIX, plus the 10-year Treasury yield and the effective federal funds rate, from FRED.
2. **Clean (pandas)**: drop market-holiday rows, align all series on one trading calendar, and log exactly how many rows were dropped or filled.
3. **Transform**: daily returns, 20- and 50-day moving averages, 20-day rolling volatility, drawdowns from the running peak, an unusual-move flag, and VIX volatility regimes.
4. **Analyze (SQL / DuckDB)**: seven business questions answered with SQL over a star schema.
5. **Model for Power BI**: star-schema CSVs (`dim_date`, `dim_index`, `fact_market_daily`).
6. **Communicate**: a one-page KPI dashboard, six charts, and a plain-language briefing memo.
7. **Test**: 14 pytest checks on cleaning, calculations, the star schema and SQL reconciliation.

## Key results (Jan 2, 2024 - Dec 16, 2026)

See **[RESULTS.md](RESULTS.md)** for every computed table and **[briefing_memo.md](briefing_memo.md)** for the one-page analyst memo.

- 743 trading days analyzed. 33 market-holiday rows dropped (30 in 2024-2026), plus 1 partial row on 2026-12-17 when only the Dow had published a close.
- Total return since the end of 2023: S&P 500 +46.21%, Dow +27.13%, Nasdaq Composite +56.21%.
- Deepest drawdown, all three indices on 2025-04-08: S&P 500 -18.90%, Dow -16.37%, Nasdaq -24.32%. VIX peaked at 52.33 that day.
- Unusual-move days (|daily return| > 2 x prior 20-day standard deviation): S&P 500 51, Dow 58, Nasdaq 52.
- As of Dec 16, 2026 all three indices were below their 20- and 50-day moving averages, and the VIX (23.77) was in the high-volatility regime.

## Data sources

All data comes from the Federal Reserve Bank of St. Louis (FRED), downloaded as CSV with no API key (`https://fred.stlouisfed.org/graph/fredgraph.csv?id=<SERIES_ID>`). The raw files are kept unchanged in `data/raw/` as a snapshot; `data/raw/SOURCES.json` records pull times and SHA-256 checksums.

| Series ID | Description | Frequency | FRED page | Pulled (CT) | Coverage in file |
|---|---|---|---|---|---|
| SP500 | S&P 500 | Daily close | [SP500](https://fred.stlouisfed.org/series/SP500) | 2026-12-17 21:40 CT | 2016-12-19 to 2026-12-16 |
| DJIA | Dow Jones Industrial Average | Daily close | [DJIA](https://fred.stlouisfed.org/series/DJIA) | 2026-12-17 21:40 CT | 2016-12-19 to 2026-12-17 |
| NASDAQCOM | Nasdaq Composite | Daily close | [NASDAQCOM](https://fred.stlouisfed.org/series/NASDAQCOM) | 2026-12-17 21:40 CT | 1971-02-05 to 2026-12-16 |
| VIXCLS | CBOE Volatility Index: VIX | Daily close | [VIXCLS](https://fred.stlouisfed.org/series/VIXCLS) | 2026-12-17 21:41 CT | 1990-01-02 to 2026-12-16 |
| DGS10 | Market Yield on U.S. Treasury Securities at 10-Year Constant Maturity | Daily, percent | [DGS10](https://fred.stlouisfed.org/series/DGS10) | 2026-12-17 21:43 CT | 1962-01-02 to 2026-12-16 |
| DFF | Federal Funds Effective Rate | Daily (incl. weekends), percent | [DFF](https://fred.stlouisfed.org/series/DFF) | 2026-12-17 21:43 CT | 1954-07-01 to 2026-12-16 |

Analysis window: **2024-01-01 through 2026-12-16**, the latest date on which every series has a value. Data from 2023-09-01 is loaded only as a warm-up so the 50-day moving averages and 20-day volatility are complete on the first 2024 trading day.

## Methodology

- **Cleaning**: a row where all three indices are missing is a market holiday and is dropped. The Dow is published one day ahead of the other series, so rows after the last date where all series are present are dropped. The 10-year Treasury is blank on some bond-market holidays; the last published value is carried forward (7 values). Fed funds (published every day) is matched to equity trading days.
- **Daily return**: close / previous trading day's close - 1.
- **Moving averages**: simple 20- and 50-trading-day averages of the close. Trend = "Uptrend" when MA20 > MA50.
- **Rolling volatility**: standard deviation of daily returns over the last 20 trading days; annualized by multiplying by sqrt(252).
- **Drawdown**: close / highest close so far - 1.
- **Unusual-move flag**: |daily return| > 2 x the standard deviation of daily returns over the **previous** 20 trading days (shifted one day so today's move is not part of its own threshold).
- **Volatility regimes**: trading days split into thirds by VIX level (terciles computed from the data: Low <= 15.65, High > 18.21).

## SQL business questions (`sql/`)

| Query | Question |
|---|---|
| `q1_yearly_returns.sql` | How did each index perform each calendar year? |
| `q2_unusual_moves_by_year.sql` | How many unusual moves happened per index per year, up vs down? |
| `q3_worst_drawdowns.sql` | What was each index's deepest drawdown, and when? |
| `q4_vix_on_unusual_days.sql` | Was the VIX higher on unusual S&P 500 days than on normal days? |
| `q5_trend_and_biggest_moves.sql` | What is the latest trend read, and what were the five biggest daily moves? |
| `q6_volatility_regimes.sql` | How does each index behave in calm vs stressed markets? |
| `q7_rates_context.sql` | Where did interest rates start and end, and where were they at the deepest drawdown? |

## Power BI

Load the three CSVs in `output/powerbi/` and relate `fact_market_daily[date_key]` to `dim_date[date_key]` and `fact_market_daily[index_id]` to `dim_index[index_id]` (many-to-one).

## Repository layout

```
.
├── README.md
├── RESULTS.md              # every computed number
├── briefing_memo.md        # one-page plain-language briefing
├── requirements.txt
├── charts/                 # 00_dashboard.png + 6 charts
├── data/
│   ├── raw/                # unchanged FRED snapshot + SOURCES.json
│   └── processed/          # cleaned wide data and long metrics
├── output/
│   ├── powerbi/            # star schema: dim_date, dim_index, fact_market_daily
│   ├── sql_results/        # output of each SQL query
│   ├── yearly_summary.csv
│   ├── period_summary.csv
│   ├── volatility_regimes.csv
│   └── run_summary.json
├── sql/                    # DuckDB queries
├── src/
│   ├── pipeline.py         # clean, compute, SQL, export, charts, dashboard
│   └── report.py           # writes RESULTS.md and briefing_memo.md from outputs
└── tests/test_pipeline.py
```

## Reproduce

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
python src/pipeline.py     # uses the raw snapshot; downloads from FRED only if a file is missing
python src/report.py
python -m pytest -q
```

If you re-download the data later, FRED may have revised values, so results can differ slightly from this snapshot.

## Author

Elliot Cassem, data analyst, Nashville, TN. [LinkedIn](https://www.linkedin.com/in/elliot-cassem/) | [GitHub](https://github.com/cassem96-arch)

*Not investment advice.*
