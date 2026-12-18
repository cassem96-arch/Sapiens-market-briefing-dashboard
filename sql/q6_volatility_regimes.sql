-- Q6: How does each index behave in calm vs stressed markets?
-- Regimes are VIX terciles over the analysis period (cut points computed from the data).
SELECT i.index_name, f.vol_regime,
       COUNT(*) AS trading_days,
       ROUND(AVG(f.daily_return) * 100, 3) AS avg_daily_return_pct,
       ROUND(AVG(ABS(f.daily_return)) * 100, 3) AS avg_abs_daily_return_pct,
       ROUND(STDDEV_SAMP(f.daily_return) * SQRT(252) * 100, 2) AS annualized_vol_pct,
       SUM(f.unusual_move) AS unusual_moves,
       ROUND(100.0 * SUM(f.unusual_move) / COUNT(*), 2) AS pct_days_unusual
FROM fact_market_daily f JOIN dim_index i USING (index_id)
GROUP BY i.index_name, f.vol_regime
ORDER BY i.index_name,
         CASE f.vol_regime WHEN 'Low (VIX calm)' THEN 1 WHEN 'Medium' THEN 2 ELSE 3 END;
