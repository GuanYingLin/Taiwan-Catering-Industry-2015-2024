-- 問題：六大上市櫃餐飲集團 2024 年誰的營業利益率最高？比 2023 年變好還是變差？
-- 做法：同一張表 2024 與 2023 自我 JOIN，算利益率差（百分點）並排名。
--       revenue_mil 已經是財報「地區別資訊」揭露的台灣營收，這裡直接用，不能再乘一次。
--       注意：集團財報（合併報表）和經濟部調查平均口徑不同，不拿來直接相減。
SELECT RANK() OVER (ORDER BY a.operating_margin_pct DESC) AS rank_2024,
       a.company_name,
       a.market_segment,
       ROUND(a.revenue_mil, 0)                             AS tw_revenue_mil,
       a.gross_margin_pct,
       a.operating_margin_pct                              AS op_margin_2024,
       b.operating_margin_pct                              AS op_margin_2023,
       ROUND(a.operating_margin_pct - b.operating_margin_pct, 2) AS change_pt
FROM T08_m6_chart_listed_groups_financials_clean a
JOIN T08_m6_chart_listed_groups_financials_clean b
  ON a.company_code = b.company_code AND a.year = 2024 AND b.year = 2023
ORDER BY rank_2024;
