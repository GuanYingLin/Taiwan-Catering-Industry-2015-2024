-- 問題：2015 到 2024 年名目營業額成長，有多少是「賣得比較貴」，有多少是「賣得比較多」？
-- 做法：比較 2015 與 2024 年平均；價格貢獻 ＝ (名目成長 − 實質成長) ÷ 名目成長。
--       主要用「外食費」平減（餐廳賣的東西的價格）；食物類、總指數只當對照，
--       看換一個物價指標，結論的強度會怎麼變。
WITH monthly AS (
    SELECT CAST(substr(year_month, 1, 4) AS INTEGER) AS year,
           catering_revenue_index                          AS nominal,
           cpi_dining_out,
           cpi_food,
           cpi_total,
           catering_revenue_index / cpi_dining_out * 100.0 AS real_dining,
           catering_revenue_index / cpi_food * 100.0       AS real_food,
           catering_revenue_index / cpi_total * 100.0      AS real_total
    FROM T01_m1_chart_real_vs_nominal_revenue_clean
),
yearly AS (
    SELECT year, AVG(nominal) AS nominal,
           AVG(cpi_dining_out) AS cpi_dining, AVG(cpi_food) AS cpi_food, AVG(cpi_total) AS cpi_total,
           AVG(real_dining) AS real_dining, AVG(real_food) AS real_food, AVG(real_total) AS real_total
    FROM monthly GROUP BY year
),
ends AS (
    SELECT a.nominal AS n15, b.nominal AS n24,
           a.cpi_dining AS cd15, b.cpi_dining AS cd24,
           a.cpi_food AS cf15, b.cpi_food AS cf24,
           a.cpi_total AS ct15, b.cpi_total AS ct24,
           a.real_dining AS rd15, b.real_dining AS rd24,
           a.real_food AS rf15, b.real_food AS rf24,
           a.real_total AS rt15, b.real_total AS rt24
    FROM yearly a JOIN yearly b ON a.year = 2015 AND b.year = 2024
),
unioned AS (
    SELECT '外食費（主要）' AS deflator, 1 AS ord, n24 / n15 AS nom, cd24 / cd15 AS cpi, rd24 / rd15 AS rea FROM ends
    UNION ALL
    SELECT '食物類（對照）', 2, n24 / n15, cf24 / cf15, rf24 / rf15 FROM ends
    UNION ALL
    SELECT '總指數（對照）', 3, n24 / n15, ct24 / ct15, rt24 / rt15 FROM ends
)
SELECT deflator,
       ROUND(100.0 * (nom - 1), 2) AS nominal_growth_pct,
       ROUND(100.0 * (cpi - 1), 2) AS cpi_growth_pct,
       ROUND(100.0 * (rea - 1), 2) AS real_growth_pct,
       ROUND(100.0 * (nom - rea) / (nom - 1), 1) AS price_share_of_growth_pct
FROM unioned
ORDER BY ord;
