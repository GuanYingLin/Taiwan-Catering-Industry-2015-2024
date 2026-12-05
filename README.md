# 台灣餐飲業 2015–2024：產業成本、物價與市場集中度分析

用政府公開資料，回答一個問題：**這十年在台灣開一間小餐廳，是變容易還是變難？**

**工具**：Python（pandas）、SQLite、Tableau｜**授權**：MIT

→ [**Tableau 線上互動圖表**](https://public.tableau.com/app/profile/guanying.lin/viz/V320152024_17925689929200/sheet34)

---

## 結論先講

營業額看起來一直在長，但扣掉物價上漲後成長有限，2024 年甚至比 2023 年少；同時食材和人事成本變貴，生意又集中在大型業者手上。**小店的生存空間越來越小。**

## 三個問題和答案

**1. 成本有沒有變重？** 有。
- 經濟部調查有資料的 8 個年度（2015–2024，缺 2016、2021）平均：食材成本約占營收 46%、人事約 27%、租金約 5%。
- 基本工資十年調高：時薪 115 → 183 元（+59.1%），月薪 19,273 → 27,470 元（+42.5%）。
- 業者自己回報的困難（2024）：食材價格波動 65.6%、人事成本高 51.1%。

**2. 營業額創新高，是真的賣得更多嗎？** 沒有那麼多。
- 2015 → 2024 名目營業額指數 +27.8%，但同期物價（不含蔬果的消費者物價指數）也漲了 12.8%，扣掉物價後實際成長約 13.3%。
- 2024 年和 2023 年比：名目只多 0.4%，扣掉物價後是 **−1.4%**。

**3. 錢都流到哪裡？** 集中在少數大業者。
- 2024 年底在營的餐飲業約 15.1 萬家，其中 73.8% 是免用統一發票的小店，26.2% 是開發票的一般營業人。
- 用營業稅的門檻（小店每月營業額 20 萬元以下）推估：小店每月 10 萬、20 萬、30 萬三種情境下，開發票的業者分別拿走全產業約 87%、74%、61% 的營業額。
- 6 家上市櫃餐飲集團（王品、瓦城、八方雲集、安心、漢來、三商）在台灣的營收約 474.6 億元：家數只占開發票業者的 0.015%，營收卻占 6.17%。
- 住宿及餐飲業每月平均歇業家數：2015 年約 497 家 → 2024 年約 738 家。

---

## 資料從哪裡來

| 機關 | 資料 | 格式 |
|---|---|---|
| 主計總處 | 消費者物價指數（每月） | XML |
| 經濟部統計處 | 餐飲業營業額指數（每月） | CSV |
| 經濟部統計處 | 餐飲業經營實況調查（收支結構 8 份、經營困難 9 份） | PDF |
| 勞動部 | 基本工資調整紀錄 | CSV |
| 財政部 | 全國營業（稅籍）登記，約 171 萬筆 | CSV（322MB） |
| 經濟部商業發展署 | 每月歇業家數 | CSV |
| 證交所公開資訊觀測站 | 6 家上市櫃餐飲集團 2024 年損益表 | HTML |

完整的來源連結與欄位說明：[Google 試算表](https://docs.google.com/spreadsheets/d/1NGXTpjD4F5hlUCm73f-_YXu_pQgJCeZQPGhaMuyEoq4/preview?usp=sharing)

## 資料流程

```mermaid
flowchart LR
   subgraph S1["1. 原始資料（不修改）"]
       direction TB
       A1["物價、營業額<br/>XML / CSV"]
       A2["經濟部調查<br/>PDF 17 份"]
       A3["基本工資<br/>CSV"]
       A4["稅籍、歇業家數<br/>CSV"]
       A5["上市集團財報<br/>HTML 6 份"]
   end

   subgraph S2["2. Python 清理與計算"]
       direction TB
       B1["物價平減"]
       B2["PDF 表格取數字"]
       B3["工資整理成每月一筆"]
       B4["篩出餐飲業、算歇業"]
       B5["營收集中度推估"]
   end

   subgraph S3["3. 產出"]
       direction TB
       C1["py/成品/<br/>11 份乾淨 CSV"]
       C2[("catering_analysis.sqlite<br/>同樣 11 張表")]
       C3["Tableau 圖表"]
   end

   A1 --> B1
   A2 --> B2
   A3 --> B3
   A4 --> B4
   B4 --> B5
   A5 --> B5
   B1 --> C1
   B2 --> C1
   B3 --> C1
   B4 --> C1
   B5 --> C1
   C1 --> C2
   C1 --> C3
```

## 每支程式在做什麼

`run_pipeline.py` 會依照下面的順序一支一支執行，任何一支出錯就停下來並顯示錯誤。

| 順序 | 程式（在 `py/`） | 做什麼 |
|---|---|---|
| 1 | `00_rename_m2_survey_pdfs.py` | 把 17 份經濟部 PDF 統一改成「年份＋類別」的檔名 |
| 2 | `00_inspect_m4_registry.py` | 先讀稅籍大檔的前 3 筆，確認欄位沒變 |
| 3 | `T01_T02_T03_m1_etl_revenue_and_cpi.py` | 讀物價 XML 和營業額 CSV，算出扣掉物價後的實質營業額 |
| 4 | `T05_T06_m2_load_survey_data.py` | 從 PDF 取出成本結構和經營困難的比例 |
| 5 | `T07_m3_etl_minimum_wage.py` | 把不定期的基本工資公告，整理成 2015–2024 每月一筆 |
| 6 | `T09_T10_m4_etl_registry_and_closings.py` | 稅籍大檔每次讀 5 萬筆，只留下餐飲業（行業代號 56）；整理每月歇業家數 |
| 7 | `T04_m5_calc_pareto_stress_test.py` | 用營業稅門檻推估小店和開發票業者各拿走多少營業額 |
| 8 | `T08_m6_parse_listed_groups_financials.py` | 讀 6 家上市集團損益表，只算台灣的營收 |
| 9 | `T08_m6_calc_capital_monopoly.py` | 算上市集團的家數占比和營收占比 |

## 執行方式

```bash
pip install -r requirements.txt
python py/run_pipeline.py
```

財政部稅籍檔有 322MB，沒有放進 GitHub。**沒有這個檔案時**，程式會跳過第 2、6 步，改用 `py/成品/` 裡已經整理好的餐飲業名單和歇業家數，其他步驟照常執行，結果一樣。想從頭跑，請從[政府資料開放平臺](https://data.gov.tw/dataset/9400)下載，放到 `資料來源/m4/T10_m4_raw_active_registry_snapshot_raw.csv`。

資料庫 `py/catering_analysis.sqlite` 每次執行都會重新產生（GitHub 上放的是壓縮檔 `catering_analysis.sqlite.zip`）。

## 目前的限制與下一步

這是學習用的版本，以下是已知的不足：

- **物價用的是「不含蔬果的總物價指數」**，不是外食價格。後來的結訓專題（[catering-startup-risk](https://github.com/GuanYingLin/catering-startup-risk)）改用主計總處的「外食費」指數，比較貼近餐廳實際漲價。
- **經濟部 2016、2021 年沒有收支結構資料**；2018 年起改用營所稅資料推估，前後年度不能直接比較。
- **營收集中度是推估，不是實際數字**：小店不開發票，沒有實際營業額，只能用稅法門檻做三種情境。
- **資料庫只是把 CSV 存起來**，還沒有用 SQL 做分析；每次都整個重建，沒有排程，也沒有自動化測試。

## 相關專案

1. **本專案**：產業層級，看整個餐飲業。
2. [M-System 餐飲門市人事成本模擬系統](https://github.com/GuanYingLin/catering-labor-allocation-engine)：把本專案的成本結構和基本工資，用在一間門市「多請一個人划不划算」。
3. [餐飲個店創業前財務風險評估系統](https://github.com/GuanYingLin/catering-startup-risk)：開店前評估能不能賺錢、多久回本（[線上系統](https://catering-startup-risk.streamlit.app/)）。

## 目錄

```text
Taiwan-Catering-Industry-2015-2024/
├── 資料來源/          # 原始資料（不修改）：m1 物價與營業額、m2 經濟部 PDF、m3 基本工資、m4 歇業家數、m6 上市集團財報
└── py/
    ├── run_pipeline.py                  # 依序執行全部程式
    ├── 00_*.py、T01–T10_*.py            # 各步驟程式（見上表）
    ├── catering_analysis.sqlite.zip     # SQLite 資料庫（壓縮）
    └── 成品/                            # 11 份乾淨 CSV（Tableau 使用）
```
