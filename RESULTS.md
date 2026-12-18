# RESULTS: Daily Market Briefing Dashboard

*Independent portfolio project recreating the type of market-briefing work I did as a remote data analyst at Sapien; uses public data, not Sapien client data.*

All numbers below were computed by `python src/pipeline.py` from the raw FRED snapshot in `data/raw/`. Analysis window: 2024-01-02 to 2026-12-16 (743 trading days).

## Data cleaning

- Rows loaded from 2023-09-01 (warm-up for the 50-day windows) through the latest date: **860**
- Market-holiday rows dropped (all three indices missing): **33** (30 of them fall in 2024-2026)
- Partial rows after the common end date dropped: **1** (2026-12-17: only the Dow had a close that day)
- 10-year Treasury values carried forward on bond-market holidays: **7**; Fed funds: **0**
- Missing values remaining after cleaning: **0**
- Rows kept including warm-up: **826**

## Period summary (Jan 2, 2024 to 2026-12-16)

| Index | End-2023 close | Close 2026-12-16 | Total return | Annualized volatility | Max drawdown | Max drawdown date | Unusual-move days | Latest trend | Latest drawdown |
|---|---|---|---|---|---|---|---|---|---|
| S&P 500 | 4,769.83 | 6,974.08 | +46.21% | 15.88% | -18.90% | 2025-04-08 | 51 | Downtrend (MA20 < MA50) | -10.81% |
| Dow Jones | 37,689.54 | 47,916.42 | +27.13% | 14.40% | -16.37% | 2025-04-08 | 58 | Downtrend (MA20 < MA50) | -11.84% |
| Nasdaq Composite | 15,011.35 | 23,448.50 | +56.21% | 21.64% | -24.32% | 2025-04-08 | 52 | Downtrend (MA20 < MA50) | -15.04% |

## Calendar-year returns, volatility, drawdowns and unusual-move days

| Index | Year | Trading days | Return | Annualized volatility | Deepest drawdown | Unusual-move days | Up flags | Down flags | Best day | Worst day |
|---|---|---|---|---|---|---|---|---|---|---|
| S&P 500 | 2024 | 252 | +23.31% | 12.65% | -8.49% | 14 | 5 | 9 | +2.53% (2024-11-06) | -3.00% (2024-08-05) |
| S&P 500 | 2025 | 250 | +16.39% | 18.75% | -18.90% | 17 | 8 | 9 | +9.52% (2025-04-09) | -5.97% (2025-04-04) |
| S&P 500 | 2026 | 241 | +1.88% | 15.69% | -11.84% | 20 | 10 | 10 | +4.73% (2026-11-23) | -4.36% (2026-11-05) |
| Dow Jones | 2024 | 252 | +12.88% | 11.37% | -6.06% | 16 | 9 | 7 | +3.57% (2024-11-06) | -2.60% (2024-08-05) |
| Dow Jones | 2025 | 250 | +12.97% | 16.68% | -16.37% | 20 | 8 | 12 | +7.87% (2025-04-09) | -5.50% (2025-04-04) |
| Dow Jones | 2026 | 241 | -0.31% | 14.72% | -12.21% | 22 | 10 | 12 | +3.03% (2026-11-04) | -3.44% (2026-11-05) |
| Nasdaq Composite | 2024 | 252 | +28.64% | 18.08% | -13.15% | 20 | 7 | 13 | +2.96% (2024-02-22) | -3.64% (2024-07-24) |
| Nasdaq Composite | 2025 | 250 | +20.36% | 24.37% | -24.32% | 15 | 6 | 9 | +12.16% (2025-04-09) | -5.97% (2025-04-03) |
| Nasdaq Composite | 2026 | 241 | +0.89% | 22.11% | -18.05% | 17 | 8 | 9 | +6.51% (2026-11-23) | -5.52% (2026-11-05) |

2026 figures are year to date through 2026-12-16. Year returns are measured from the prior year-end close.

## Volatility regimes (VIX terciles)

Cut points computed from the VIX over the analysis period: Low <= **15.65**, Medium, High > **18.21**.

| Index | Regime | Trading days | Avg daily return | Avg absolute daily move | Annualized volatility | Unusual-move days | Share of days flagged |
|---|---|---|---|---|---|---|---|
| S&P 500 | Low (VIX calm) | 249 | +0.215% | 0.466% | 8.87% | 11 | 4.42% |
| S&P 500 | Medium | 249 | +0.154% | 0.579% | 11.58% | 11 | 4.42% |
| S&P 500 | High (VIX stressed) | 245 | -0.205% | 0.994% | 22.89% | 29 | 11.84% |
| Dow Jones | Low (VIX calm) | 249 | +0.150% | 0.470% | 9.24% | 14 | 5.62% |
| Dow Jones | Medium | 249 | +0.147% | 0.559% | 11.62% | 13 | 5.22% |
| Dow Jones | High (VIX stressed) | 245 | -0.191% | 0.881% | 19.67% | 31 | 12.65% |
| Nasdaq Composite | Low (VIX calm) | 249 | +0.283% | 0.665% | 13.22% | 12 | 4.82% |
| Nasdaq Composite | Medium | 249 | +0.186% | 0.858% | 17.27% | 11 | 4.42% |
| Nasdaq Composite | High (VIX stressed) | 245 | -0.267% | 1.356% | 29.99% | 29 | 11.84% |

## VIX

- Average: **17.76**; latest (2026-12-16): **23.77**
- Low: **11.86** on 2024-05-21; high: **52.33** on 2025-04-08

## Interest rates

- 10-year Treasury yield (DGS10): **3.95%** on 2024-01-02 to **4.90%** on 2026-12-16 (+0.95 pp); low 3.63% on 2024-09-16, high 5.31% on 2026-10-05
- Effective federal funds rate (DFF): **5.33%** on 2024-01-02 to **4.14%** on 2026-12-16 (-1.19 pp); low 3.62% on 2026-05-19, high 5.33% on 2024-01-02

## SQL results

### q1_yearly_returns

| index_name | year | prev_year_close | year_end_close | year_return_pct |
|---|---|---|---|---|
| Dow Jones Industrial Average | 2024 | 37689.54 | 42544.22 | 12.88 |
| Dow Jones Industrial Average | 2025 | 42544.22 | 48063.29 | 12.97 |
| Dow Jones Industrial Average | 2026 | 48063.29 | 47916.42 | -0.31 |
| Nasdaq Composite | 2024 | 15011.35 | 19310.79 | 28.64 |
| Nasdaq Composite | 2025 | 19310.79 | 23241.99 | 20.36 |
| Nasdaq Composite | 2026 | 23241.99 | 23448.5 | 0.89 |
| S&P 500 | 2024 | 4769.83 | 5881.63 | 23.31 |
| S&P 500 | 2025 | 5881.63 | 6845.5 | 16.39 |
| S&P 500 | 2026 | 6845.5 | 6974.08 | 1.88 |

### q2_unusual_moves_by_year

| index_name | year | trading_days | unusual_moves | unusual_up | unusual_down | pct_days_unusual |
|---|---|---|---|---|---|---|
| Dow Jones Industrial Average | 2024 | 252 | 16.0 | 9.0 | 7.0 | 6.35 |
| Nasdaq Composite | 2024 | 252 | 20.0 | 7.0 | 13.0 | 7.94 |
| S&P 500 | 2024 | 252 | 14.0 | 5.0 | 9.0 | 5.56 |
| Dow Jones Industrial Average | 2025 | 250 | 20.0 | 8.0 | 12.0 | 8.0 |
| Nasdaq Composite | 2025 | 250 | 15.0 | 6.0 | 9.0 | 6.0 |
| S&P 500 | 2025 | 250 | 17.0 | 8.0 | 9.0 | 6.8 |
| Dow Jones Industrial Average | 2026 | 241 | 22.0 | 10.0 | 12.0 | 9.13 |
| Nasdaq Composite | 2026 | 241 | 17.0 | 8.0 | 9.0 | 7.05 |
| S&P 500 | 2026 | 241 | 20.0 | 10.0 | 10.0 | 8.3 |

### q3_worst_drawdowns

| index_name | trough_date | close_at_trough | prior_peak | max_drawdown_pct |
|---|---|---|---|---|
| Nasdaq Composite | 2025-04-08 | 15267.91 | 20173.89 | -24.32 |
| S&P 500 | 2025-04-08 | 4982.77 | 6144.15 | -18.9 |
| Dow Jones Industrial Average | 2025-04-08 | 37645.59 | 45014.04 | -16.37 |

### q4_vix_on_unusual_days

| day_type | days | avg_vix | median_vix | avg_abs_daily_return_pct |
|---|---|---|---|---|
| Normal day | 692 | 17.54 | 16.56 | 0.56 |
| Unusual S&P 500 move | 51 | 20.83 | 19.03 | 2.25 |

### q5_trend_and_biggest_moves

| index_name | item | date | close | ma20 | ma50 | detail | unusual_move |
|---|---|---|---|---|---|---|---|
| Dow Jones Industrial Average | latest trend | 2026-12-16 | 47916.42 | 49855.75 | 51165.76 | Downtrend (MA20 < MA50) |  |
| Dow Jones Industrial Average | top-1 daily move | 2025-04-09 |  |  |  | 7.87% | 1 |
| Dow Jones Industrial Average | top-2 daily move | 2025-04-04 |  |  |  | -5.5% | 1 |
| Dow Jones Industrial Average | top-3 daily move | 2025-04-03 |  |  |  | -3.98% | 1 |
| Dow Jones Industrial Average | top-4 daily move | 2024-11-06 |  |  |  | 3.57% | 1 |
| Dow Jones Industrial Average | top-5 daily move | 2026-11-05 |  |  |  | -3.44% | 1 |
| Nasdaq Composite | latest trend | 2026-12-16 | 23448.5 | 23904.74 | 25136.47 | Downtrend (MA20 < MA50) |  |
| Nasdaq Composite | top-1 daily move | 2025-04-09 |  |  |  | 12.16% | 1 |
| Nasdaq Composite | top-2 daily move | 2026-11-23 |  |  |  | 6.51% | 1 |
| Nasdaq Composite | top-3 daily move | 2025-04-03 |  |  |  | -5.97% | 1 |
| Nasdaq Composite | top-4 daily move | 2025-04-04 |  |  |  | -5.82% | 1 |
| Nasdaq Composite | top-5 daily move | 2026-11-05 |  |  |  | -5.52% | 1 |
| S&P 500 | latest trend | 2026-12-16 | 6974.08 | 7194.21 | 7460.41 | Downtrend (MA20 < MA50) |  |
| S&P 500 | top-1 daily move | 2025-04-09 |  |  |  | 9.52% | 1 |
| S&P 500 | top-2 daily move | 2025-04-04 |  |  |  | -5.97% | 1 |
| S&P 500 | top-3 daily move | 2025-04-03 |  |  |  | -4.84% | 1 |
| S&P 500 | top-4 daily move | 2026-11-23 |  |  |  | 4.73% | 1 |
| S&P 500 | top-5 daily move | 2026-11-05 |  |  |  | -4.36% | 1 |

### q6_volatility_regimes

| index_name | vol_regime | trading_days | avg_daily_return_pct | avg_abs_daily_return_pct | annualized_vol_pct | unusual_moves | pct_days_unusual |
|---|---|---|---|---|---|---|---|
| Dow Jones Industrial Average | Low (VIX calm) | 249 | 0.15 | 0.47 | 9.24 | 14.0 | 5.62 |
| Dow Jones Industrial Average | Medium | 249 | 0.147 | 0.559 | 11.62 | 13.0 | 5.22 |
| Dow Jones Industrial Average | High (VIX stressed) | 245 | -0.191 | 0.881 | 19.67 | 31.0 | 12.65 |
| Nasdaq Composite | Low (VIX calm) | 249 | 0.283 | 0.665 | 13.22 | 12.0 | 4.82 |
| Nasdaq Composite | Medium | 249 | 0.186 | 0.858 | 17.27 | 11.0 | 4.42 |
| Nasdaq Composite | High (VIX stressed) | 245 | -0.267 | 1.356 | 29.99 | 29.0 | 11.84 |
| S&P 500 | Low (VIX calm) | 249 | 0.215 | 0.466 | 8.87 | 11.0 | 4.42 |
| S&P 500 | Medium | 249 | 0.154 | 0.579 | 11.58 | 11.0 | 4.42 |
| S&P 500 | High (VIX stressed) | 245 | -0.205 | 0.994 | 22.89 | 29.0 | 11.84 |

### q7_rates_context

| point | date | ust10y | fed_funds | vix |
|---|---|---|---|---|
| Deepest S&P 500 drawdown | 2025-04-08 | 4.26 | 4.33 | 52.33 |
| Latest 2026 (YTD) |  | 4.9 | 4.14 |  |
| Year-end 2024 |  | 4.58 | 4.33 |  |
| Year-end 2025 |  | 4.18 | 3.64 |  |

## Power BI star schema

- `output/powerbi/dim_date.csv`: 743 rows
- `output/powerbi/dim_index.csv`: 3 rows
- `output/powerbi/fact_market_daily.csv`: 2229 rows (one per trading day per index)
