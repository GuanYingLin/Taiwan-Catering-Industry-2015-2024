-- 問題：食材、人事、租金三項成本率，哪一個和營業利益率關係最強？
-- 做法：只取官方有資料的年度（2016、2021 為空），用 SQL 直接算皮爾森相關係數。
--       相關係數只代表「一起變動的程度」，8 個年度很少，不能當因果。
WITH d AS (
    SELECT cogs_ratio AS cogs, wage_ratio AS wage, rent_ratio AS rent, profit_margin AS m
    FROM T05_m2_chart_cost_structure_annual_clean
    WHERE data_status = 'Official_Actual'
),
s AS (
    SELECT COUNT(*) AS n,
           SUM(m) AS sm, SUM(m * m) AS smm,
           SUM(cogs) AS sc, SUM(cogs * cogs) AS scc, SUM(cogs * m) AS scm,
           SUM(wage) AS sw, SUM(wage * wage) AS sww, SUM(wage * m) AS swm,
           SUM(rent) AS sr, SUM(rent * rent) AS srr, SUM(rent * m) AS srm,
           AVG(cogs) AS avg_cogs, AVG(wage) AS avg_wage, AVG(rent) AS avg_rent, AVG(m) AS avg_margin
    FROM d
)
SELECT n AS years_used,
       ROUND(avg_cogs, 2)   AS avg_cogs_ratio,
       ROUND(avg_wage, 2)   AS avg_wage_ratio,
       ROUND(avg_rent, 2)   AS avg_rent_ratio,
       ROUND(avg_margin, 2) AS avg_margin,
       ROUND((n * scm - sc * sm) / SQRT((n * scc - sc * sc) * (n * smm - sm * sm)), 2) AS corr_cogs_margin,
       ROUND((n * swm - sw * sm) / SQRT((n * sww - sw * sw) * (n * smm - sm * sm)), 2) AS corr_wage_margin,
       ROUND((n * srm - sr * sm) / SQRT((n * srr - sr * sr) * (n * smm - sm * sm)), 2) AS corr_rent_margin
FROM s;
