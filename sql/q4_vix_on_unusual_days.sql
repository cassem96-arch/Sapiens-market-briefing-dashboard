-- Q4: Was market fear (VIX) higher on days with an unusual S&P 500 move than on normal days?
SELECT CASE WHEN f.unusual_move = 1 THEN 'Unusual S&P 500 move' ELSE 'Normal day' END AS day_type,
       COUNT(*) AS days,
       ROUND(AVG(f.vix_close), 2) AS avg_vix,
       ROUND(MEDIAN(f.vix_close), 2) AS median_vix,
       ROUND(AVG(ABS(f.daily_return)) * 100, 2) AS avg_abs_daily_return_pct
FROM fact_market_daily f
WHERE f.index_id = 'SP500'
GROUP BY 1
ORDER BY 1;
