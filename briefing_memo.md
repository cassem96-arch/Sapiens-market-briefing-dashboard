# Executive Market Briefing

*Independent portfolio project built on public FRED market data.*
*Window: Jan 2, 2024 to 2026-12-16 (743 trading days)*

## Headline Scorecard

| Metric | Close (2026-12-16) | 3Y Total | 2026 YTD | Max Drawdown | Off Peak Now |
|---|---|---|---|---|---|
| S&P 500 | 6,974.08 | +46.21% | +1.88% | -18.90% (2025-04-08) | -10.81% |
| Dow Jones | 47,916.42 | +27.13% | -0.31% | -16.37% (2025-04-08) | -11.84% |
| Nasdaq Composite | 23,448.50 | +56.21% | +0.89% | -24.32% (2025-04-08) | -15.04% |

- **VIX:** 23.77 on 2026-12-16 (High (VIX stressed)); three-year average 17.76, peak 52.33 on 2025-04-08.
- **Rates:** Effective Fed Funds moved from 5.33% to 4.14% (-1.19 pp), hitting a cycle low of 3.62% before two late-2026 hikes. The 10-year Treasury climbed from 3.95% to 4.90% (+0.95 pp), peaking at 5.31% on 2026-10-05.
- **Yield curve (10Y minus Fed Funds):** Started inverted at -1.38 pp and sits at +0.76 pp today (332 inverted trading days vs. 411 normal days).

## What Happened

U.S. equities had a strong three-year run overall, led by the Nasdaq (+56.21%) and the S&P 500 (+46.21%), with the Dow trailing at +27.13%. Most of those gains came in 2024 (S&P +23.31%) and 2025 (S&P +16.39%). Through December 16, 2026, all three benchmarks are roughly flat for the year (S&P +1.88%, Dow -0.31%, Nasdaq +0.89%).

Two drawdowns shaped the window. The deepest hit on 2025-04-08 during the spring 2025 selloff (widely linked to the April 2025 U.S. tariff announcements), taking the S&P 500 down -18.90%, the Dow -16.37%, and the Nasdaq -24.32% as VIX spiked to 52.33. The rebound was fast: the S&P 500 jumped +9.52% the next day and both the S&P 500 and Nasdaq reclaimed their prior highs 55 trading days later. The second pullback arrived in Q4 2026 after the October 6 cycle highs, leaving the S&P 500 -10.81% off its peak and the Nasdaq -15.04% off its peak.

## Why It Matters

Risk is not evenly spread across time. Splitting the 743 trading days into VIX terciles (cut points at 15.65 and 18.21) shows how sharply market behavior shifts under stress. In the calm regime, S&P 500 annualized volatility was 8.87% with an average daily return of +0.215%. In the stressed regime, annualized volatility jumped to 22.89% and the average daily return flipped to -0.205%. Unusual-move days (sessions exceeding 2x the prior 20-day standard deviation) also picked up each year on the S&P 500: 14 in 2024, 17 in 2025, and 20 in 2026.

## Market Regimes (2024-2026)

| Phase | Window | Days | S&P 500 | Dow | Nasdaq | Avg / Max VIX | 10Y Yield |
|---|---|---|---|---|---|---|---|
| Rate-Cut Rally & Curve Normalization | 2024-01-02 to 2025-02-19 | 284 | +28.81% | +18.41% | +33.61% | 15.70 / 38.57 | 3.95% -> 4.53% |
| Spring 2025 Selloff (Peak to Trough) | 2025-02-20 to 2025-04-08 | 34 | -18.90% | -15.65% | -23.87% | 23.79 / 52.33 | 4.50% -> 4.26% |
| Recovery & Expansion to Cycle Highs | 2025-04-09 to 2026-10-06 | 375 | +56.92% | +36.86% | +80.77% | 18.35 / 40.72 | 4.34% -> 5.27% |
| Q4 2026 Pullback & Higher-Rates Reset | 2026-10-07 to 2026-12-16 | 50 | -10.81% | -7.00% | -15.04% | 20.95 / 35.89 | 5.28% -> 4.90% |

## What to Watch

- **Short-term trend:** Every index currently sits below both its 20-day and 50-day moving averages (S&P 500 at 6,974.08 vs. 20-day average 7,194.21). Reclaiming the 20-day average is the first concrete sign that the Q4 selloff is stabilizing.
- **Volatility normalization:** VIX is at 23.77. A move back below 18.21 would pull the market out of the high-stress tercile.
- **Long-end yields:** The Q4 pullback lined up with the 10-year Treasury pushing above 5% (peaking at 5.31%) and Fed Funds stepping back up to 4.14%. Watch whether long yields cool off from the current 4.90% level.

*Every number above is generated programmatically from public FRED series (SP500, DJIA, NASDAQCOM, VIXCLS, DGS10, DFF). See RESULTS.md for the full audit trail. Not investment advice.*
