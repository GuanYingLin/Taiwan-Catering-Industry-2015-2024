-- 問題：2020 年 7 月之後，餐飲業每月歇業家數是不是比之前多？多多少？
-- 做法：用 CASE 把 120 個月切成「2020/6 以前」和「2020/7 以後」兩段，比較月平均與年度合計。
WITH labeled AS (
    SELECT year_month,
           catering_closings_count AS closings,
           CASE WHEN year_month < '2020-07' THEN 'before' ELSE 'after' END AS period
    FROM T09_m4_chart_catering_closings_monthly_clean
),
agg AS (
    SELECT period, COUNT(*) AS months, AVG(closings) AS avg_monthly
    FROM labeled
    GROUP BY period
)
SELECT b.months  AS months_before,
       ROUND(b.avg_monthly, 1) AS avg_monthly_before,
       a.months  AS months_after,
       ROUND(a.avg_monthly, 1) AS avg_monthly_after,
       ROUND(100.0 * (a.avg_monthly / b.avg_monthly - 1), 1) AS increase_pct
FROM agg b JOIN agg a ON b.period = 'before' AND a.period = 'after';
