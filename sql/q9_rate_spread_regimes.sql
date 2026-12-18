-- Q9: how each index did while the 10Y was below fed funds (inverted) vs above it.
-- TODO: redo this with 2Y-10Y once DGS2 is added, it is the more common curve measure.
SELECT i.index_name,
       f.curve_state,
       COUNT(*) AS trading_days,
       ROUND(AVG(f.rate_spread), 2) AS avg_spread_pp,
       ROUND(AVG(f.daily_return) * 100, 3) AS avg_daily_return_pct,
       ROUND(STDDEV_SAMP(f.daily_return) * SQRT(252) * 100, 2) AS annualized_vol_pct,
       ROUND(AVG(f.vix_close), 2) AS avg_vix,
       SUM(f.unusual_move) AS unusual_moves
FROM fact_market_daily f
JOIN dim_index i USING (index_id)
GROUP BY i.index_name, f.curve_state
ORDER BY i.index_name, f.curve_state;
