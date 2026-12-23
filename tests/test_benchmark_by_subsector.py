"""T11：從經濟部 PDF 重算的產業基準，要和創業風險評估系統使用的數字一致。"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "py"))
from T11_m2_benchmark_by_subsector import benchmarks  # noqa: E402

# catering-startup-risk/engine.py 的 BENCHMARKS：(平均, 最低, 最高)
USED_IN_STARTUP_RISK = {
    "餐館業": {"food": (0.4586, 0.4411, 0.4762), "labor": (0.2548, 0.2250, 0.2740),
             "rent": (0.0572, 0.0537, 0.0598), "pre_dep_margin": (0.1431, 0.1118, 0.1811)},
    "飲料店業": {"food": (0.4631, 0.4545, 0.4740), "labor": (0.2585, 0.2215, 0.2799),
              "rent": (0.0521, 0.0420, 0.0619), "pre_dep_margin": (0.1465, 0.1362, 0.1663)},
}


@pytest.mark.parametrize("industry", USED_IN_STARTUP_RISK)
def test_benchmarks_match_startup_risk(industry):
    result = benchmarks()[industry]
    for key, expected in USED_IN_STARTUP_RISK[industry].items():
        assert result[key] == pytest.approx(expected, abs=0.0002)  # 容許四捨五入的差
