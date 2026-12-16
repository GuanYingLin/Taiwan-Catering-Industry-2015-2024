-- 問題：2024 年底在營的餐飲業，免開發票的小規模營業人占多少？哪些縣市最多？
-- 做法：只算設立日期（民國年月日）在 1131231 以前的稅籍，和 T04 模組使用同一個截斷日；
--       用地址前三個字當縣市，GROUP BY 之後排名。
SELECT substr(營業地址, 1, 3) AS city,
       COUNT(*) AS total,
       SUM(CASE WHEN 使用統一發票 = 'N' THEN 1 ELSE 0 END) AS exempt_n,
       SUM(CASE WHEN 使用統一發票 = 'Y' THEN 1 ELSE 0 END) AS invoice_y,
       ROUND(100.0 * SUM(CASE WHEN 使用統一發票 = 'N' THEN 1 ELSE 0 END) / COUNT(*), 1) AS exempt_pct
FROM T10_m4_active_registry_snapshot_clean
WHERE CAST(設立日期 AS INTEGER) <= 1131231
GROUP BY city
ORDER BY total DESC
LIMIT 8;
