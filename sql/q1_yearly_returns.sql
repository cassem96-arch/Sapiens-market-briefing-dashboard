-- Q1: How did each index perform each calendar year?
-- Year return = last close of the year / last close of the previous year - 1.
-- For 2024 the previous close is implied from the first 2024 daily return.
WITH ordered AS (
  SELECT f.index_id, d.year, d.date, f.close, f.daily_return,
         ROW_NUMBER() OVER (PARTITION BY f.index_id, d.year ORDER BY d.date DESC) AS rn_last,
         ROW_NUMBER() OVER (PARTITION BY f.index_id, d.year ORDER BY d.date ASC)  AS rn_first
  FROM fact_market_daily f JOIN dim_date d USING (date_key)
),
year_end AS (
  SELECT index_id, year, close AS end_close FROM ordered WHERE rn_last = 1
),
year_start AS (
  SELECT index_id, year, close / (1 + daily_return) AS prev_close FROM ordered WHERE rn_first = 1
)
SELECT i.index_name, e.year,
       ROUND(s.prev_close, 2) AS prev_year_close,
       ROUND(e.end_close, 2)  AS year_end_close,
       ROUND((e.end_close / s.prev_close - 1) * 100, 2) AS year_return_pct
FROM year_end e
JOIN year_start s USING (index_id, year)
JOIN dim_index i USING (index_id)
ORDER BY i.index_name, e.year;
