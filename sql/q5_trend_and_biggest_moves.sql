-- Q5: What is the latest trend read (20-day vs 50-day moving average) and what were the
-- five biggest single-day moves for each index? (briefing talking points)
WITH latest AS (
  SELECT f.*, d.date,
         ROW_NUMBER() OVER (PARTITION BY f.index_id ORDER BY d.date DESC) AS rn
  FROM fact_market_daily f JOIN dim_date d USING (date_key)
),
moves AS (
  SELECT f.index_id, d.date, f.daily_return, f.unusual_move,
         ROW_NUMBER() OVER (PARTITION BY f.index_id ORDER BY ABS(f.daily_return) DESC) AS rk
  FROM fact_market_daily f JOIN dim_date d USING (date_key)
)
SELECT i.index_name, 'latest trend' AS item, CAST(l.date AS DATE) AS date,
       ROUND(l.close, 2) AS close, ROUND(l.ma20, 2) AS ma20, ROUND(l.ma50, 2) AS ma50,
       l.trend AS detail, NULL::INTEGER AS unusual_move
FROM latest l JOIN dim_index i USING (index_id) WHERE l.rn = 1
UNION ALL
SELECT i.index_name, 'top-' || m.rk || ' daily move', CAST(m.date AS DATE) AS date,
       NULL, NULL, NULL,
       CAST(ROUND(m.daily_return * 100, 2) AS VARCHAR) || '%', m.unusual_move
FROM moves m JOIN dim_index i USING (index_id) WHERE m.rk <= 5
ORDER BY index_name, item;
