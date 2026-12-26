-- 問題：扣掉物價之後，餐飲業營業額每年成長多少？帳面金額（推估）又成長多少？
-- 做法：把 120 個月平均成年度，用 LAG() 取前一年，算年增率；
--       帳面 > 0 但扣物價後 < 0 的年份標成「價漲量縮」。
-- 資料表：T01（官方營業額指數已扣除物價；帳面金額指數 = 官方指數 × 外食費 CPI ÷ 100，為推估值）
WITH yearly AS (
    SELECT CAST(substr(year_month, 1, 4) AS INTEGER) AS year,
           AVG(catering_revenue_index)    AS real_index,
           AVG(cpi_dining_out)            AS cpi_dining,
           AVG(nominal_revenue_index_est) AS nominal
    FROM T01_m1_chart_real_vs_nominal_revenue_clean
    GROUP BY year
),
yoy AS (
    SELECT year,
           real_index,
           100.0 * (real_index / LAG(real_index) OVER (ORDER BY year) - 1) AS real_yoy,
           100.0 * (cpi_dining / LAG(cpi_dining) OVER (ORDER BY year) - 1) AS cpi_dining_yoy,
           100.0 * (nominal    / LAG(nominal)    OVER (ORDER BY year) - 1) AS nominal_yoy
    FROM yearly
)
SELECT year,
       ROUND(real_index, 2)     AS real_index,
       ROUND(real_yoy, 2)       AS real_yoy_pct,
       ROUND(cpi_dining_yoy, 2) AS dining_out_cpi_yoy_pct,
       ROUND(nominal_yoy, 2)    AS nominal_est_yoy_pct,
       CASE WHEN nominal_yoy > 0 AND real_yoy < 0 THEN '價漲量縮' ELSE '' END AS flag
FROM yoy
ORDER BY year;
