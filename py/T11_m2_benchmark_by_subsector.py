"""從經濟部調查 PDF 重算餐館業、飲料店業的成本率與利潤率（2018–2024）。

「餐飲個店創業前財務風險評估系統」的產業基準就是這裡的結果。
只讀 PDF、只印結果，不寫入 py/成品/ 和資料庫，也不在 run_pipeline.py 的步驟裡。

算法：
- 各項比率 = 該項金額 ÷ 全年營業收入；營業淨利率（折舊前）= 營業利益率 + 折舊率。
- 平均是 6 個調查年的簡單平均（缺 2021 年）；最低、最高取 6 年中的極值。
- 2018 年起改用營所稅資料推估，和之前口徑不同，所以不用 2015、2017 年。

用法：python py/T11_m2_benchmark_by_subsector.py
"""
import re
from pathlib import Path

from pypdf import PdfReader

DATA_DIR = Path(__file__).resolve().parent.parent / "資料來源" / "m2"
YEARS = (2018, 2019, 2020, 2022, 2023, 2024)
INDUSTRIES = {"5611": "餐館業", "5631": "飲料店業"}
# 數字欄的位置（扣掉行業代號與名稱後）：收入、支出合計、銷貨成本、薪資福利、租金、稅捐、折舊 …… 最後一欄是營業利益
REVENUE, COGS, LABOR, RENT, DEPRECIATION, PROFIT = 0, 2, 3, 4, 6, -1


def read_year(year):
    """回傳 {行業代號: [數字欄]}。"""
    path = DATA_DIR / f"{year}_m2_cost_structure_raw.pdf"
    text = "\n".join(page.extract_text() for page in PdfReader(path).pages)
    rows = {}
    for line in text.split("\n"):
        code = line.strip()[:4]
        if code in INDUSTRIES and code not in rows:
            numbers = re.findall(r"(?<!\S)-?\d[\d,]*(?!\S)", line.strip()[4:])
            rows[code] = [int(n.replace(",", "")) for n in numbers]
    return rows


def yearly_ratios():
    """回傳 {行業: {比率名稱: {年: 值}}}。"""
    out = {name: {"food": {}, "labor": {}, "rent": {}, "pre_dep_margin": {}}
           for name in INDUSTRIES.values()}
    for year in YEARS:
        rows = read_year(year)
        for code, name in INDUSTRIES.items():
            v = rows[code]
            revenue = v[REVENUE]
            out[name]["food"][year] = v[COGS] / revenue
            out[name]["labor"][year] = v[LABOR] / revenue
            out[name]["rent"][year] = v[RENT] / revenue
            out[name]["pre_dep_margin"][year] = (v[PROFIT] + v[DEPRECIATION]) / revenue
    return out


def benchmarks():
    """回傳 {行業: {比率名稱: (平均, 最低, 最高)}}，取到小數第 4 位。"""
    return {name: {key: tuple(round(x, 4) for x in (sum(s.values()) / len(s), min(s.values()), max(s.values())))
                   for key, s in items.items()}
            for name, items in yearly_ratios().items()}


if __name__ == "__main__":
    labels = {"food": "食材（銷貨成本）", "labor": "人事", "rent": "租金", "pre_dep_margin": "營業淨利率（折舊前）"}
    for industry, items in yearly_ratios().items():
        print(f"\n{industry}  " + "  ".join(str(y) for y in YEARS))
        for key, series in items.items():
            print(f"  {labels[key]}: " + "  ".join(f"{series[y]:.2%}" for y in YEARS))
    print("\n平均、最低、最高：")
    for industry, items in benchmarks().items():
        for key, (avg, low, high) in items.items():
            print(f"  {industry} {labels[key]}: {avg:.2%}（{low:.2%}–{high:.2%}）")
