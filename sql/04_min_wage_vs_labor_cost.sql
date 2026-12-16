-- 問題：基本工資每年調高，餐飲業的人事成本占營收比有沒有跟著變高？
-- 做法：取每年 12 月的基本工資（年底水準），和當年人事成本率、營業利益率並排；
--       用 JOIN 把月資料表（T07）和年資料表（T05）接起來。
SELECT w.year,
       w.min_wage_hourly                          AS hourly_wage_dec,
       ROUND(100.0 * (w.min_wage_hourly * 1.0 / LAG(w.min_wage_hourly) OVER (ORDER BY w.year) - 1), 1) AS hourly_wage_yoy_pct,
       c.wage_ratio                               AS labor_cost_ratio_pct,
       c.profit_margin                            AS operating_margin_pct
FROM (
    SELECT CAST(substr(year_month, 1, 4) AS INTEGER) AS year, min_wage_hourly
    FROM T07_m3_chart_minimum_wage_monthly_clean
    WHERE substr(year_month, 6, 2) = '12'
) AS w
LEFT JOIN T05_m2_chart_cost_structure_annual_clean AS c
       ON c.year = w.year AND c.data_status = 'Official_Actual'
ORDER BY w.year;
