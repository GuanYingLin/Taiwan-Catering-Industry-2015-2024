"""SQL 查詢與資料庫的自動化測試。

測試對象是專案已提交的 py/catering_analysis.sqlite.zip（解壓到暫存資料夾，唯讀），
和 README 上公布的數字同一版。測試只讀取，不改任何資料與計算結果。

執行：  pip install -r requirements-dev.txt  &&  python -m pytest -q
"""
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "sql"))
import run_queries as rq  # noqa: E402

EXPECTED_TABLES = {
    "T01_m1_chart_real_vs_nominal_revenue_clean": 120,
    "T02_m1_catering_revenue_monthly_clean": 120,
    "T03_m1_macro_cpi_monthly_clean": 120,
    "T04_m5_chart_pareto_stress_test_2024_clean": 4,
    "T05_m2_chart_cost_structure_annual_clean": 10,
    "T06_m2_chart_operating_obstacles_annual_clean": 9,
    "T07_m3_chart_minimum_wage_monthly_clean": 120,
    "T08_m6_chart_listed_groups_financials_clean": 12,
    "T08_v2_chart_capital_monopoly_clean": 4,
    "T09_m4_chart_catering_closings_monthly_clean": 120,
    "T10_m4_active_registry_snapshot_clean": 182286,
}


@pytest.fixture(scope="session")
def conn(tmp_path_factory):
    c = rq.open_db(workdir=tmp_path_factory.mktemp("db"))
    yield c
    c.close()


def one(conn, sql, *args):
    return conn.execute(sql, args).fetchone()[0]


def sql_file(number):
    return next(f for f in rq.query_files() if f.name.startswith(number))


# ---------------------------------------------------------------- 資料表結構
@pytest.mark.parametrize("table,rows", EXPECTED_TABLES.items())
def test_table_exists_with_expected_rows(conn, table, rows):
    assert one(conn, f"SELECT COUNT(*) FROM {table}") == rows


@pytest.mark.parametrize("table", [t for t, n in EXPECTED_TABLES.items() if n == 120])
def test_monthly_tables_cover_2015_01_to_2024_12_without_gaps(conn, table):
    months = [r[0] for r in conn.execute(f"SELECT year_month FROM {table} ORDER BY year_month")]
    expected = [f"{y}-{m:02d}" for y in range(2015, 2025) for m in range(1, 13)]
    assert months == expected


def test_survey_years_2016_and_2021_are_marked_missing_not_zero(conn):
    rows = conn.execute("SELECT year, revenue FROM T05_m2_chart_cost_structure_annual_clean "
                        "WHERE data_status = 'Missing_No_Data' ORDER BY year").fetchall()
    assert rows == [(2016, None), (2021, None)]


# ---------------------------------------------------------------- 欄位之間的算式一致
def test_real_revenue_equals_nominal_over_cpi(conn):
    bad = conn.execute("""SELECT COUNT(*) FROM T01_m1_chart_real_vs_nominal_revenue_clean
        WHERE ABS(dining_out_real_revenue_index_calc - catering_revenue_index / cpi_dining_out * 100) > 0.02
           OR ABS(total_real_revenue_index_calc - catering_revenue_index / cpi_total * 100) > 0.02""").fetchone()[0]
    assert bad == 0


def test_cpi_columns_are_named_after_what_they_contain(conn):
    """欄位名稱即內容：不再有 cpi_food_related、cpi_core_index 這類名不符實的別名。"""
    def columns(table):
        return [r[1] for r in conn.execute(f"PRAGMA table_info({table})")]
    assert columns("T03_m1_macro_cpi_monthly_clean") == [
        "year_month", "cpi_total", "cpi_dining_out", "cpi_food", "data_status"]
    assert columns("T01_m1_chart_real_vs_nominal_revenue_clean") == [
        "year_month", "catering_revenue_index", "cpi_total", "cpi_dining_out", "cpi_food",
        "dining_out_real_revenue_index_calc", "total_real_revenue_index_calc"]


def test_cpi_series_are_rebased_to_2021_equals_100(conn):
    for col in ("cpi_total", "cpi_dining_out", "cpi_food"):
        avg_2021 = one(conn, f"SELECT AVG({col}) FROM T03_m1_macro_cpi_monthly_clean "
                             "WHERE substr(year_month, 1, 4) = '2021'")
        assert avg_2021 == pytest.approx(100, abs=0.01), col


def test_cost_ratios_match_amounts(conn):
    bad = conn.execute("""SELECT COUNT(*) FROM T05_m2_chart_cost_structure_annual_clean
        WHERE data_status = 'Official_Actual' AND (
              ABS(cogs_ratio   - 100.0 * cogs / revenue) > 0.01
           OR ABS(wage_ratio   - 100.0 * wage_expense / revenue) > 0.01
           OR ABS(rent_ratio   - 100.0 * rent_expense / revenue) > 0.01
           OR ABS(profit_margin - 100.0 * operating_profit / revenue) > 0.01)""").fetchone()[0]
    assert bad == 0


def test_stress_test_percentages_sum_to_100(conn):
    bad = conn.execute("SELECT COUNT(*) FROM T04_m5_chart_pareto_stress_test_2024_clean "
                       "WHERE ABS(exempt_pct + invoice_pct - 100) > 0.011").fetchone()[0]
    assert bad == 0


def test_capital_concentration_shares_sum_to_100_per_metric(conn):
    rows = conn.execute("SELECT Metric, SUM(Value_Pct) FROM T08_v2_chart_capital_monopoly_clean "
                        "GROUP BY Metric").fetchall()
    assert len(rows) == 2
    assert all(abs(total - 100) < 0.01 for _, total in rows)


def test_registry_has_unique_tax_ids_and_valid_invoice_flag(conn):
    assert one(conn, "SELECT COUNT(*) - COUNT(DISTINCT 統一編號) FROM T10_m4_active_registry_snapshot_clean") == 0
    flags = {r[0] for r in conn.execute("SELECT DISTINCT 使用統一發票 FROM T10_m4_active_registry_snapshot_clean")}
    assert flags == {"N", "Y"}


# ---------------------------------------------------------------- 重現 README 的數字
def test_readme_registry_population_reproduced_by_sql(conn):
    """T04 使用的在營母體：設立日期 ≤ 民國 113/12/31，免稅 111,689、應稅 39,594。"""
    n, y = conn.execute("""SELECT SUM(使用統一發票 = 'N'), SUM(使用統一發票 = 'Y')
                           FROM T10_m4_active_registry_snapshot_clean
                           WHERE CAST(設立日期 AS INTEGER) <= 1131231""").fetchone()
    assert (n, y) == (111689, 39594)
    assert round(100.0 * n / (n + y), 2) == 73.83
    stored = conn.execute("SELECT exempt_count, invoice_count FROM T04_m5_chart_pareto_stress_test_2024_clean "
                          "WHERE scenario LIKE '基準%'").fetchone()
    assert stored == (n, y)


def test_readme_stress_test_scenarios_reproduced(conn):
    n = 111689
    total_revenue = 1037770.0  # 與 T05 2024 年營業額相同（見 T04 腳本的 REV_2024_TOTAL）
    assert one(conn, "SELECT revenue FROM T05_m2_chart_cost_structure_annual_clean WHERE year = 2024") == total_revenue
    for monthly_wan, invoice_pct in ((10, 87.09), (20, 74.17), (30, 61.26)):
        exempt_pct = round(n * monthly_wan * 12 / 100 / total_revenue * 100, 2)
        assert round(100 - exempt_pct, 2) == pytest.approx(invoice_pct, abs=0.011)


def test_readme_cost_structure_averages(conn):
    cogs, wage, rent = conn.execute(
        "SELECT AVG(cogs_ratio), AVG(wage_ratio), AVG(rent_ratio) FROM T05_m2_chart_cost_structure_annual_clean "
        "WHERE data_status = 'Official_Actual'").fetchone()
    assert (round(cogs, 2), round(wage, 2), round(rent, 2)) == (46.01, 26.53, 5.47)


def test_readme_min_wage_increase_over_ten_years(conn):
    first = conn.execute("SELECT min_wage_monthly, min_wage_hourly FROM T07_m3_chart_minimum_wage_monthly_clean "
                         "WHERE year_month = '2015-01'").fetchone()
    last = conn.execute("SELECT min_wage_monthly, min_wage_hourly FROM T07_m3_chart_minimum_wage_monthly_clean "
                        "WHERE year_month = '2024-12'").fetchone()
    assert round(100 * (last[1] / first[1] - 1), 1) == 59.1
    assert round(100 * (last[0] / first[0] - 1), 1) == 42.5


def test_readme_listed_group_concentration(conn):
    pct = one(conn, "SELECT Value_Pct FROM T08_v2_chart_capital_monopoly_clean "
                    "WHERE Metric = '營收佔比' AND Category = '上市六大集團'")
    assert pct == 6.29
    assert one(conn, "SELECT COUNT(DISTINCT company_code) FROM T08_m6_chart_listed_groups_financials_clean") == 6


# ---------------------------------------------------------------- 八支分析查詢
def test_all_eight_queries_exist_and_return_rows(conn):
    files = rq.query_files()
    assert [f.name[:2] for f in files] == ["01", "02", "03", "04", "05", "06", "07", "08"]
    for f in files:
        cols, rows = rq.run_query(conn, f)
        assert cols and rows, f.name


def test_q01_2024_is_price_up_volume_down(conn):
    cols, rows = rq.run_query(conn, sql_file("01"))
    by_year = {r[0]: dict(zip(cols, r)) for r in rows}
    assert by_year[2015]["nominal_yoy_pct"] is None            # 第一年沒有前一年可比
    assert by_year[2024]["nominal_yoy_pct"] == pytest.approx(0.41, abs=0.02)
    assert by_year[2024]["real_yoy_pct"] == pytest.approx(-2.66, abs=0.02)
    assert by_year[2024]["flag"] == "價漲量縮"
    assert by_year[2023]["flag"] == ""
    assert by_year[2023]["real_yoy_pct"] > 0                    # 2023 年實質也成長


def test_q02_ten_year_growth_and_price_share(conn):
    cols, rows = rq.run_query(conn, sql_file("02"))
    r = {row[0]: dict(zip(cols, row)) for row in rows}
    assert list(r) == ["外食費（主要）", "食物類（對照）", "總指數（對照）"]
    main = r["外食費（主要）"]
    assert main["nominal_growth_pct"] == pytest.approx(27.76, abs=0.02)
    assert main["cpi_growth_pct"] == pytest.approx(24.22, abs=0.02)
    assert main["real_growth_pct"] == pytest.approx(2.85, abs=0.05)
    assert main["price_share_of_growth_pct"] == pytest.approx(89.7, abs=0.2)   # README：近 9 成來自菜單調價
    # 換指標只改變強度、不改變方向：價格貢獻 總指數 < 外食費 < 食物類
    assert (r["總指數（對照）"]["price_share_of_growth_pct"] < main["price_share_of_growth_pct"]
            < r["食物類（對照）"]["price_share_of_growth_pct"])
    assert all(v["nominal_growth_pct"] == main["nominal_growth_pct"] for v in r.values())


def test_q03_correlation_signs_and_range(conn):
    cols, rows = rq.run_query(conn, sql_file("03"))
    r = dict(zip(cols, rows[0]))
    assert r["years_used"] == 8
    assert r["corr_cogs_margin"] < -0.8                         # 食材成本率與利潤率明顯反向
    assert r["corr_wage_margin"] < 0
    assert all(-1 <= r[k] <= 1 for k in ("corr_cogs_margin", "corr_wage_margin", "corr_rent_margin"))


def test_q03_correlation_matches_python_calculation(conn):
    rows = conn.execute("SELECT cogs_ratio, profit_margin FROM T05_m2_chart_cost_structure_annual_clean "
                        "WHERE data_status = 'Official_Actual'").fetchall()
    xs, ys = zip(*rows)
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    cov = sum((x - mx) * (y - my) for x, y in rows)
    corr = cov / (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5
    cols, res = rq.run_query(conn, sql_file("03"))
    assert dict(zip(cols, res[0]))["corr_cogs_margin"] == pytest.approx(corr, abs=0.005)


def test_q04_wage_series_is_increasing_and_joins_survey_years_only(conn):
    cols, rows = rq.run_query(conn, sql_file("04"))
    assert [r[0] for r in rows] == list(range(2015, 2025))
    wages = [r[1] for r in rows]
    assert wages == sorted(wages)
    ratio = {r[0]: r[3] for r in rows}
    assert ratio[2016] is None and ratio[2021] is None          # 調查缺年度不補值
    assert ratio[2024] == 22.9


def test_q05_closings_increase_after_2020_07(conn):
    cols, rows = rq.run_query(conn, sql_file("05"))
    r = dict(zip(cols, rows[0]))
    assert (r["months_before"], r["months_after"]) == (66, 54)
    assert r["avg_monthly_before"] == pytest.approx(538.5, abs=0.1)
    assert r["avg_monthly_after"] == pytest.approx(681.6, abs=0.1)
    assert r["increase_pct"] == pytest.approx(26.6, abs=0.1)


def test_q06_city_counts_are_consistent(conn):
    cols, rows = rq.run_query(conn, sql_file("06"))
    assert len(rows) == 8
    totals = [r[1] for r in rows]
    assert totals == sorted(totals, reverse=True)
    for city, total, n, y, pct in rows:
        assert n + y == total
        assert pct == pytest.approx(100.0 * n / total, abs=0.06)
    assert sum(totals) < 111689 + 39594                         # 前 8 縣市不會超過全國母體


def test_q07_ranking_has_six_groups_with_no_ties_in_rank_order(conn):
    cols, rows = rq.run_query(conn, sql_file("07"))
    assert len(rows) == 6
    margins = [r[cols.index("op_margin_2024")] for r in rows]
    assert margins == sorted(margins, reverse=True)
    names = [r[1] for r in rows]
    assert names[0] == "八方雲集" and names[-1] == "安心餐飲"


def test_q07_taiwan_revenue_is_not_weighted_twice(conn):
    """revenue_mil 匯入時已乘過台灣占比；六家合計要等於 README 的 484.0 億元。"""
    cols, rows = rq.run_query(conn, sql_file("07"))
    revenue = {r[1]: r[cols.index("tw_revenue_mil")] for r in rows}
    assert revenue["王品"] == 17999
    assert sum(revenue.values()) / 100 == pytest.approx(484.04, abs=0.05)


def test_q08_top_obstacle_is_ingredients_in_most_years(conn):
    cols, rows = rq.run_query(conn, sql_file("08"))
    tops = [r[-1] for r in rows]
    assert len(tops) == 9
    assert tops.count("食材波動") >= 6
    assert set(tops) <= {"食材波動", "房租高", "人力高漲"}
