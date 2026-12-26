"""
資料工程模組一：餐飲業營業額與物價 ETL 管線 (T01_T02_T03_m1_etl_revenue_and_cpi.py)

【指數定義（2026-12-26 更正）】
經濟部「營業額指數」的公式是：原指數（當月營業額 ÷ 基期平均月營業額）÷ 各業物價指數，
所以它本身已經扣除物價，是實質指數。
出處：https://www.moea.gov.tw/Mns/dos/content/Content.aspx?menu_id=6832
舊版把它當成名目指數又除一次外食費指數，等於扣了兩次物價，相關欄位與結論已移除。

【輸出欄位】
- T03：cpi_total（總指數）、cpi_dining_out（17.外食費）、cpi_food（一.食物類）
- T01：catering_revenue_index（官方指數，已扣除物價）、
       nominal_revenue_index_est（推估的帳面金額指數 = 官方指數 × 外食費指數 ÷ 100）
   ⚠️ 下游 Tableau 工作表若引用舊欄位名稱，需改接上列新名稱後重新發布。
"""

import sqlite3
import xml.etree.ElementTree as ET
from pathlib import Path
import pandas as pd

# 1. 動態相對路徑解析 (Dynamic Relative Path Resolution)
try:
    SCRIPT_DIR = Path(__file__).resolve().parent
except NameError:
    SCRIPT_DIR = Path.cwd()

BASE_DIR = SCRIPT_DIR.parent if SCRIPT_DIR.name == "py" else SCRIPT_DIR
SCRIPT_DIR = BASE_DIR / "py"

DATA_DIR = BASE_DIR / "資料來源" / "m1"
FINISHED_DIR = SCRIPT_DIR / "成品"
DB_PATH = SCRIPT_DIR / "catering_analysis.sqlite"
FINISHED_DIR.mkdir(parents=True, exist_ok=True)

# 2. 經濟部營業額指數解析與 ISO 8601 時序標準化 (T02 Extraction & Normalization)
rev_file = DATA_DIR / "T02_m1_catering_revenue_monthly_raw.csv"
try:
    df_rev_raw = pd.read_csv(rev_file, encoding="utf-8")
except UnicodeDecodeError:
    df_rev_raw = pd.read_csv(rev_file, encoding="big5")

cat_df = df_rev_raw[
    (df_rev_raw["行業別"].str.strip() == "餐飲業")
    & (df_rev_raw["統計項目"] == "營業額指數")
].copy()

def roc_to_ym(x):
    s = str(x).strip()
    return f"{int(s[:3]) + 1911}-{s[3:]}" if len(s) == 5 else f"{int(s[:2]) + 1911}-{s[2:]}"

cat_df["year_month"] = cat_df["資料期(民國年)"].apply(roc_to_ym)
cat_df["catering_revenue_index"] = pd.to_numeric(cat_df["統計值(指數)"], errors="coerce")
cat_df["data_status"] = "Official_Actual"

df_t02 = (
    cat_df[(cat_df["year_month"] >= "2015-01") & (cat_df["year_month"] <= "2024-12")][
        ["year_month", "catering_revenue_index", "data_status"]
    ]
    .sort_values("year_month")
    .reset_index(drop=True)
)

# 3. 主計總處 XML 基本分類物價指數解析與標準化欄位鎖定 (T03 XML Parsing)
cpi_file = DATA_DIR / "T03_m1_macro_cpi_monthly_raw.xml"
tree = ET.parse(cpi_file)
root = tree.getroot()

cpi_records = []
for obs in root.findall(".//Obs"):
    item = obs.findtext("Item")
    period = obs.findtext("TIME_PERIOD")
    val_type = obs.findtext("TYPE")
    val = obs.findtext("Item_VALUE")
    if val_type == "原始值" and period and val:
        cpi_records.append({
            "item": item,
            "year_month": period.replace("M", "-"),
            "val": float(val)
        })

df_cpi_parsed = pd.DataFrame(cpi_records)
df_cpi_pivot = df_cpi_parsed.pivot_table(index="year_month", columns="item", values="val").reset_index()

df_t03 = pd.DataFrame({
    "year_month": df_cpi_pivot["year_month"],
    # [標準核心指標] 消費者物價總指數 (全民民生通膨基準線)
    "cpi_total": df_cpi_pivot["總指數(指數基期：民國110年=100)"],
    # [標準核心指標] 17.外食費指數 (純餐飲終端售價，無蔬果氣候雜訊)
    "cpi_dining_out": df_cpi_pivot["17.外食費(指數基期：民國110年=100)"],
    # [參考大類指標] 一.食物類指數
    "cpi_food": df_cpi_pivot["一.食物類(指數基期：民國110年=100)"],
    "data_status": "Official_Actual"
})
df_t03 = (
    df_t03[(df_t03["year_month"] >= "2015-01") & (df_t03["year_month"] <= "2024-12")]
    .sort_values("year_month")
    .reset_index(drop=True)
)

# 4. 推估帳面金額指數 (T01)
# 官方營業額指數已扣除物價；乘回外食費指數，推估顧客實際付出的金額走勢
df_t01 = pd.merge(
    df_t02[["year_month", "catering_revenue_index"]],
    df_t03[["year_month", "cpi_total", "cpi_dining_out", "cpi_food"]],
    on="year_month"
)
df_t01["nominal_revenue_index_est"] = round(
    df_t01["catering_revenue_index"] * df_t01["cpi_dining_out"] / 100, 2
)

# 5. 標準化產出與雙軌持久化落地 (Clean CSV & SQLite)
df_t01.to_csv(FINISHED_DIR / "T01_m1_chart_real_vs_nominal_revenue_clean.csv", index=False, encoding="utf-8-sig")
df_t02.to_csv(FINISHED_DIR / "T02_m1_catering_revenue_monthly_clean.csv", index=False, encoding="utf-8-sig")
df_t03.to_csv(FINISHED_DIR / "T03_m1_macro_cpi_monthly_clean.csv", index=False, encoding="utf-8-sig")

conn = sqlite3.connect(DB_PATH)
df_t01.to_sql("T01_m1_chart_real_vs_nominal_revenue_clean", conn, if_exists="replace", index=False)
df_t02.to_sql("T02_m1_catering_revenue_monthly_clean", conn, if_exists="replace", index=False)
df_t03.to_sql("T03_m1_macro_cpi_monthly_clean", conn, if_exists="replace", index=False)
conn.close()

print("模組一 (T01, T02, T03) 處理完成，欄位名稱已與內容一致。")