-- Q2: How many unusual moves (|daily return| > 2 x prior 20-day std) happened per index per year,
-- split into up and down days?
SELECT i.index_name, d.year,
       COUNT(*) AS trading_days,
       SUM(f.unusual_move) AS unusual_moves,
       SUM(CASE WHEN f.unusual_move = 1 AND f.daily_return > 0 THEN 1 ELSE 0 END) AS unusual_up,
       SUM(CASE WHEN f.unusual_move = 1 AND f.daily_return < 0 THEN 1 ELSE 0 END) AS unusual_down,
       ROUND(100.0 * SUM(f.unusual_move) / COUNT(*), 2) AS pct_days_unusual
FROM fact_market_daily f
JOIN dim_date d USING (date_key)
JOIN dim_index i USING (index_id)
GROUP BY i.index_name, d.year
ORDER BY d.year, i.index_name;
