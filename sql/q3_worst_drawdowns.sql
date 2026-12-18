-- Q3: What was each index's deepest drawdown from its running peak, and on what date?
WITH ranked AS (
  SELECT f.index_id, d.date, f.close, f.running_peak, f.drawdown,
         ROW_NUMBER() OVER (PARTITION BY f.index_id ORDER BY f.drawdown ASC) AS rn
  FROM fact_market_daily f JOIN dim_date d USING (date_key)
)
SELECT i.index_name, r.date AS trough_date,
       ROUND(r.close, 2) AS close_at_trough,
       ROUND(r.running_peak, 2) AS prior_peak,
       ROUND(r.drawdown * 100, 2) AS max_drawdown_pct
FROM ranked r JOIN dim_index i USING (index_id)
WHERE rn = 1
ORDER BY max_drawdown_pct;
