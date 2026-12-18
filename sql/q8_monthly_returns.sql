-- Q8: monthly return and unusual-move count per index.
-- January 2024 is measured from the end-2023 close (backed out of the first daily return).
WITH ordered AS (
  SELECT f.index_id, d.year, d.month, d.year_month, d.date, f.close, f.daily_return, f.unusual_move,
         ROW_NUMBER() OVER (PARTITION BY f.index_id, d.year_month ORDER BY d.date ASC)  AS rn_first,
         ROW_NUMBER() OVER (PARTITION BY f.index_id, d.year_month ORDER BY d.date DESC) AS rn_last
  FROM fact_market_daily f JOIN dim_date d USING (date_key)
),
month_bounds AS (
  SELECT index_id, year, month, year_month,
         MAX(CASE WHEN rn_first = 1 THEN close / (1 + daily_return) END) AS prev_month_close,
         MAX(CASE WHEN rn_last  = 1 THEN close END) AS month_end_close,
         COUNT(*) AS trading_days,
         SUM(unusual_move) AS unusual_moves
  FROM ordered
  GROUP BY index_id, year, month, year_month
)
SELECT i.index_name, b.year, b.month, b.year_month, b.trading_days,
       ROUND((b.month_end_close / b.prev_month_close - 1) * 100, 2) AS month_return_pct,
       b.unusual_moves
FROM month_bounds b
JOIN dim_index i USING (index_id)
ORDER BY i.index_name, b.year_month;
