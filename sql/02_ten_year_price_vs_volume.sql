-- 問題：從不同起始年算到 2024 年，帳面金額的成長有多少是漲價、有多少是賣得比較多？
-- 做法：各起始年與 2024 年的年平均相比；價格貢獻 = (帳面成長 - 扣物價後成長) ÷ 帳面成長。
--       扣物價後成長用官方營業額指數；帳面金額為推估值（官方指數 × 外食費 CPI）。
WITH yearly AS (
    SELECT CAST(substr(year_month, 1, 4) AS INTEGER) AS year,
           AVG(catering_revenue_index)    AS real_index,
           AVG(cpi_dining_out)            AS cpi_dining,
           AVG(nominal_revenue_index_est) AS nominal
    FROM T01_m1_chart_real_vs_nominal_revenue_clean
    GROUP BY year
)
SELECT a.year AS start_year,
       ROUND(100.0 * (b.real_index / a.real_index - 1), 2) AS real_growth_pct,
       ROUND(100.0 * (b.cpi_dining / a.cpi_dining - 1), 2) AS cpi_growth_pct,
       ROUND(100.0 * (b.nominal    / a.nominal    - 1), 2) AS nominal_est_growth_pct,
       ROUND(100.0 * ((b.nominal / a.nominal - 1) - (b.real_index / a.real_index - 1))
                   / (b.nominal / a.nominal - 1), 1)       AS price_share_of_growth_pct
FROM yearly a JOIN yearly b ON b.year = 2024
WHERE a.year BETWEEN 2015 AND 2019
ORDER BY a.year;
