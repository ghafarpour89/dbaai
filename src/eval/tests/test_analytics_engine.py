"""Unit tests for Deterministic Python Analytics Engine (T01, D02, R03)."""
from __future__ import annotations

import ast
import inspect
from pathlib import Path

from src.backend import analytics_engine as ae_module
from src.backend.analytics_engine import DeterministicAnalyticsEngine

ROOT = Path(__file__).resolve().parents[3]


def test_no_exec_or_eval_in_analytics_engine() -> None:
    tree = ast.parse(inspect.getsource(ae_module))
    called_names = {
        node.func.id
        for node in ast.walk(tree)
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
    }
    assert "exec" not in called_names
    assert "eval" not in called_names


def test_filter_and_rank_one_day_and_collateral() -> None:
    engine = DeterministicAnalyticsEngine()
    res = engine.run("کدام صندوق‌های درآمد ثابت در جدول بنچمارک رقبا هم تسویه یک‌روزه دارند و هم قابلیت توثیق اعتباری؟")
    assert res is not None
    assert res.operation == "filter_and_rank"
    expected_funds = {"گنجینه زرین شهر", "اندوخته توسعه صادرات آرمانی", "ثابت پایدار الف", "اندوخته نوین الف"}
    assert set(res.metrics["funds"]) == expected_funds
    assert res.metrics["count"] == 4
    assert res.citation_chunk["source_type"] == "SYNTHETIC"


def test_ibshop_vs_top3_competitors_yield_spread() -> None:
    engine = DeterministicAnalyticsEngine()
    res = engine.run("اختلاف میانگین نرخ سود اسمی صندوق‌های درآمد ثابت آی‌بی‌شاپ با میانگین سه رقیب برتر در جدول بنچمارک چقدر است؟")
    assert res is not None
    assert res.operation == "compare_ibshop_vs_competitors"
    # iBshop fixed: (31.2 + 30.8)/2 = 31.0; Top 3 comp fixed: (32.4 + 31.8 + 31.5)/3 = 31.9; diff = -0.9
    assert abs(res.metrics["ibshop_mean"] - 31.0) < 0.01
    assert abs(res.metrics["comp_mean"] - 31.9) < 0.01
    assert abs(res.metrics["value"] - (-0.9)) < 0.01


def test_extreme_aum_and_aggregate_sum() -> None:
    engine = DeterministicAnalyticsEngine()
    res_max = engine.run("بزرگ‌ترین صندوق از نظر دارایی تحت مدیریت (AUM) در جدول بنچمارک کدام است؟")
    assert res_max is not None
    assert res_max.metrics["fund_name"] == "گنجینه زرین شهر"
    assert abs(res_max.metrics["value"] - 68.5) < 0.01

    res_sum = engine.run("مجموع دارایی تحت مدیریت (AUM) صندوق‌های آی‌بی‌شاپ در جدول بنچمارک ساختگی چند همت است؟")
    assert res_sum is not None
    # 68.5 + 34.2 + 14.8 + 11.5 + 21.0 = 150.0
    assert abs(res_sum.metrics["value"] - 150.0) < 0.01


def test_compare_two_specific_funds() -> None:
    engine = DeterministicAnalyticsEngine()
    res = engine.run("اختلاف نرخ سود اسمی صندوق مختلط گوهر نفیس تمدن با صندوق مختلط متوازن رشد ج در جدول بنچمارک چقدر است؟")
    assert res is not None
    # 37.4 - 36.1 = 1.3
    assert abs(res.metrics["value"] - 1.3) < 0.01
