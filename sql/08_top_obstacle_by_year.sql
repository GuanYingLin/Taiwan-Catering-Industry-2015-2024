-- 問題：業者回報的三大經營困難（食材波動、房租高、人力高漲），每年哪一項最多人勾選？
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
