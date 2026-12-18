# Results and checks

*Independent portfolio project built on public FRED market data.*

These are the tables behind the memo and the dashboard. `python src/pipeline.py` builds them from the FRED CSVs in `data/raw/`, and `python src/report.py` writes this file. The window is 2024-01-02 to 2026-12-16 (743 trading days).

## Cleaning

- Rows loaded from 2023-09-01 warm-up through latest raw date: **860**
- Market-holiday rows dropped (all three indices missing): **33**
- Trailing partial rows dropped after common end date: **1** (2026-12-17)
- Bond-holiday rate values carried forward: **7** (DGS10), **0** (DFF)
- Remaining missing values: **0**
- Data-quality checks passed: 8 of 8

## Period Summary (Jan 2, 2024 to 2026-12-16)

| Index | End-2023 Close | Close 2026-12-16 | Total Return | Ann. Vol | Max Drawdown | Trough Date | Flags | Latest DD |
|---|---|---|---|---|---|---|---|---|
| S&P 500 | 4,769.83 | 6,974.08 | +46.21% | 15.88% | -18.90% | 2025-04-08 | 51 | -10.81% |
| Dow Jones | 37,689.54 | 47,916.42 | +27.13% | 14.40% | -16.37% | 2025-04-08 | 58 | -11.84% |
| Nasdaq Composite | 15,011.35 | 23,448.50 | +56.21% | 21.64% | -24.32% | 2025-04-08 | 52 | -15.04% |

## Calendar-Year Breakdown

| Index | Year | Days | Return | Ann. Vol | Max DD | Flags | Up / Down | Best Day | Worst Day |
|---|---|---|---|---|---|---|---|---|---|
| S&P 500 | 2024 | 252 | +23.31% | 12.65% | -8.49% | 14 | 5 / 9 | +2.53% (2024-11-06) | -3.00% (2024-08-05) |
| S&P 500 | 2025 | 250 | +16.39% | 18.75% | -18.90% | 17 | 8 / 9 | +9.52% (2025-04-09) | -5.97% (2025-04-04) |
| S&P 500 | 2026 | 241 | +1.88% | 15.69% | -11.84% | 20 | 10 / 10 | +4.73% (2026-11-23) | -4.36% (2026-11-05) |
| Dow Jones | 2024 | 252 | +12.88% | 11.37% | -6.06% | 16 | 9 / 7 | +3.57% (2024-11-06) | -2.60% (2024-08-05) |
| Dow Jones | 2025 | 250 | +12.97% | 16.68% | -16.37% | 20 | 8 / 12 | +7.87% (2025-04-09) | -5.50% (2025-04-04) |
| Dow Jones | 2026 | 241 | -0.31% | 14.72% | -12.21% | 22 | 10 / 12 | +3.03% (2026-11-04) | -3.44% (2026-11-05) |
| Nasdaq Composite | 2024 | 252 | +28.64% | 18.08% | -13.15% | 20 | 7 / 13 | +2.96% (2024-02-22) | -3.64% (2024-07-24) |
| Nasdaq Composite | 2025 | 250 | +20.36% | 24.37% | -24.32% | 15 | 6 / 9 | +12.16% (2025-04-09) | -5.97% (2025-04-03) |
| Nasdaq Composite | 2026 | 241 | +0.89% | 22.11% | -18.05% | 17 | 8 / 9 | +6.51% (2026-11-23) | -5.52% (2026-11-05) |

## Volatility Regimes (VIX Terciles)

VIX tercile cut points: Low <= 15.65, Medium (15.65 to 18.21], High > 18.21.

| Index | Regime | Days | Avg Daily Ret | Ann. Vol | Flags | % Flagged | Avg VIX |
|---|---|---|---|---|---|---|---|
| S&P 500 | Low (VIX calm) | 249 | +0.215% | 8.87% | 11 | 4.42% | 14.13 |
| S&P 500 | Medium | 249 | +0.154% | 11.58% | 11 | 4.42% | 16.78 |
| S&P 500 | High (VIX stressed) | 245 | -0.205% | 22.89% | 29 | 11.84% | 22.46 |
| Dow Jones | Low (VIX calm) | 249 | +0.150% | 9.24% | 14 | 5.62% | 14.13 |
| Dow Jones | Medium | 249 | +0.147% | 11.62% | 13 | 5.22% | 16.78 |
| Dow Jones | High (VIX stressed) | 245 | -0.191% | 19.67% | 31 | 12.65% | 22.46 |
| Nasdaq Composite | Low (VIX calm) | 249 | +0.283% | 13.22% | 12 | 4.82% | 14.13 |
| Nasdaq Composite | Medium | 249 | +0.186% | 17.27% | 11 | 4.42% | 16.78 |
| Nasdaq Composite | High (VIX stressed) | 245 | -0.267% | 29.99% | 29 | 11.84% | 22.46 |

## Cross-Asset Daily Correlation Matrix

| Series | S&P 500 | Dow Jones | Nasdaq | VIX chg | 10Y chg |
|---|---|---|---|---|---|
| S&P 500 | +1.000 | +0.878 | +0.966 | -0.854 | -0.003 |
| Dow Jones | +0.878 | +1.000 | +0.757 | -0.771 | -0.083 |
| Nasdaq | +0.966 | +0.757 | +1.000 | -0.804 | +0.039 |
| VIX chg | -0.854 | -0.771 | -0.804 | +1.000 | -0.051 |
| 10Y chg | -0.003 | -0.083 | +0.039 | -0.051 | +1.000 |

## Rates and the yield spread

Fed funds (DFF) went from 5.33% on 2024-01-02 to 4.14% on 2026-12-16 (-1.19 pp). Its low was 3.62% on 2026-05-19 and its high 5.33% on 2024-01-02.

The 10-year Treasury yield (DGS10) went from 3.95% on 2024-01-02 to 4.90% on 2026-12-16 (+0.95 pp). It ranged from 3.63% on 2024-09-16 to 5.31% on 2026-10-05.

The 10-year minus fed funds gap moved from -1.38 pp to +0.76 pp. The low was -1.70 pp on 2024-09-16 and the high +1.43 pp on 2026-10-05. It was inverted on 332 of 743 trading days.

## SQL

I ran 9 DuckDB queries against fact_market_daily, dim_date and dim_index: q1_yearly_returns, q2_unusual_moves_by_year, q3_worst_drawdowns, q4_vix_on_unusual_days, q5_trend_and_biggest_moves, q6_volatility_regimes, q7_rates_context, q8_monthly_returns, q9_rate_spread_regimes.
