-- 問題：帳面營業額每年成長多少？扣掉外食費（餐廳菜單價格）上漲之後，實質消費量有沒有成長？
-- 做法：把 120 個月平均成年度，用 LAG() 取前一年，算年增率；
--       名目 > 0 但實質 < 0 的年份標成「價漲量縮」。
-- 資料表：T01（營業額指數 ÷ 外食費 CPI 之實質化結果，主計總處基本分類指數）
WITH yearly AS (
    SELECT CAST(substr(year_month, 1, 4) AS INTEGER) AS year,
           AVG(catering_revenue_index)                AS nominal,
           AVG(cpi_dining_out)                        AS cpi_dining,
           AVG(dining_out_real_revenue_index_calc)    AS real_dining
    FROM T01_m1_chart_real_vs_nominal_revenue_clean
    GROUP BY year
),
yoy AS (
    SELECT year,
           nominal,
           100.0 * (nominal     / LAG(nominal)     OVER (ORDER BY year) - 1) AS nominal_yoy,
           100.0 * (cpi_dining  / LAG(cpi_dining)  OVER (ORDER BY year) - 1) AS cpi_dining_yoy,
           100.0 * (real_dining / LAG(real_dining) OVER (ORDER BY year) - 1) AS real_yoy
    FROM yearly
)
SELECT year,
       ROUND(nominal, 2)        AS nominal_index,
       ROUND(nominal_yoy, 2)    AS nominal_yoy_pct,
       ROUND(cpi_dining_yoy, 2) AS dining_out_cpi_yoy_pct,
       ROUND(real_yoy, 2)       AS real_yoy_pct,
       CASE WHEN nominal_yoy > 0 AND real_yoy < 0 THEN '價漲量縮' ELSE '' END AS flag
FROM yoy
ORDER BY year;
