-- Q7: Where did interest rates start and end over the period, and what was the 10-year
-- Treasury yield on the worst S&P 500 drawdown day?
WITH sp AS (
  SELECT f.*, d.date, d.year FROM fact_market_daily f JOIN dim_date d USING (date_key)
  WHERE f.index_id = 'SP500'
),
year_end AS (
  SELECT year, ust10y, fed_funds,
         ROW_NUMBER() OVER (PARTITION BY year ORDER BY date DESC) AS rn
  FROM sp
),
trough AS (
  SELECT date, drawdown, ust10y, fed_funds, vix_close FROM sp ORDER BY drawdown ASC LIMIT 1
)
SELECT CASE WHEN year = (SELECT MAX(year) FROM sp) AND (SELECT MAX(date) FROM sp) < MAKE_DATE(year, 12, 31) THEN 'Latest ' || year || ' (YTD)' ELSE 'Year-end ' || year END AS point, NULL::DATE AS date, ROUND(ust10y, 2) AS ust10y, ROUND(fed_funds, 2) AS fed_funds, NULL::DOUBLE AS vix
FROM year_end WHERE rn = 1
UNION ALL
SELECT 'Deepest S&P 500 drawdown', CAST(date AS DATE), ROUND(ust10y, 2), ROUND(fed_funds, 2), ROUND(vix_close, 2) FROM trough
ORDER BY point;
