-- 問題：食材波動、房租高、人力高漲這三項困難，每年哪一項最多人勾選？
--       只比這三項；調查另有缺工、流動率、競爭等項目，沒有整理進資料庫，所以不能說是「所有困難裡最大的」。
-- 做法：SQLite 的多參數 MAX() 取三欄最大值，再用 CASE 對回名稱；高人力欄 2016–2017 無資料。
SELECT year,
       obs_ingredient_fluctuation AS ingredient_pct,
       obs_high_rent              AS rent_pct,
       obs_high_wage              AS wage_pct,
       CASE MAX(obs_ingredient_fluctuation, obs_high_rent, COALESCE(obs_high_wage, 0))
            WHEN obs_ingredient_fluctuation THEN '食材波動'
            WHEN obs_high_rent              THEN '房租高'
            ELSE '人力高漲' END    AS top_obstacle
FROM T06_m2_chart_operating_obstacles_annual_clean
ORDER BY year;
