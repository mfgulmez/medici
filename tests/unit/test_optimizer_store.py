"""
Tests for OptimizerResultStore — JSON-based persistent storage for optimization studies.
"""

import pytest

from src.backtest.models import OptimizationResult
from src.backtest.result_store import OptimizerResultStore


def _make_opt_result(
    best_score: float = 2.15,
    method: str = "grid",
    objective: str = "sharpe",
    combinations: int = 25,
) -> OptimizationResult:
    return OptimizationResult(
        best_params={
            "rsi_oversold": 25,
            "dip_buy_atr_multiplier": 2.0,
            "profit_take_atr_multiplier": 3.0,
        },
        best_score=best_score,
        objective=objective,
        method=method,
        total_combinations_tested=combinations,
        execution_time_seconds=1.23,
        p_value=0.012,
        is_statistically_significant=True,
        stability_score=0.85,
        top_candidates=[
            {
                "rank": 1,
                "params": {
                    "rsi_oversold": 25,
                    "dip_buy_atr_multiplier": 2.0,
                    "profit_take_atr_multiplier": 3.0,
                },
                "sharpe": 2.15,
                "return_pct": 45.2,
                "max_drawdown_pct": 8.5,
            }
        ],
    )


@pytest.fixture
def opt_store(tmp_path):
    return OptimizerResultStore(base_dir=str(tmp_path / "opt_results"))


class TestOptimizerResultStore:
    def test_save_and_load(self, opt_store):
        result = _make_opt_result(best_score=2.45, method="bayesian", objective="sharpe")
        study_id = opt_store.save(
            result,
            req_params={"funds_to_trade": ["MAC", "TCD"]},
            label="pilot_run",
        )

        assert study_id is not None
        assert "pilot_run" in study_id
        assert "bayesian" in study_id
        assert "sharpe" in study_id

        loaded = opt_store.load(study_id)
        assert loaded is not None
        assert loaded["best_score"] == pytest.approx(2.45, abs=0.01)
        assert loaded["method"] == "bayesian"
        assert loaded["objective"] == "sharpe"
        assert loaded["total_combinations_tested"] == 25
        assert len(loaded["top_candidates"]) == 1
        assert loaded["request_params"]["funds_to_trade"] == ["MAC", "TCD"]

    def test_list_results(self, opt_store):
        r1 = _make_opt_result(best_score=1.5, method="grid")
        r2 = _make_opt_result(best_score=2.5, method="random")

        id1 = opt_store.save(r1, label="first")
        id2 = opt_store.save(r2, label="second")

        results = opt_store.list_results()
        assert len(results) == 2
        assert results[0]["id"] == id2
        assert results[1]["id"] == id1
        assert results[0]["best_score"] == pytest.approx(2.5, abs=0.01)

    def test_list_results_limit(self, opt_store):
        for i in range(5):
            opt_store.save(_make_opt_result(best_score=float(i)))

        results = opt_store.list_results(limit=3)
        assert len(results) == 3

    def test_delete(self, opt_store):
        result = _make_opt_result()
        study_id = opt_store.save(result)

        assert opt_store.delete(study_id) is True
        assert opt_store.load(study_id) is None
        assert len(opt_store.list_results()) == 0

    def test_path_traversal_safety(self, opt_store):
        assert opt_store.load("../../../etc/passwd") is None
        assert opt_store.load("bt_12345") is None
        assert opt_store.delete("../../etc/passwd") is False

    def test_sanitize_nan_and_inf(self, opt_store):
        result = _make_opt_result()
        result.p_value = float("nan")
        result.stability_score = float("inf")

        study_id = opt_store.save(result)
        loaded = opt_store.load(study_id)
        assert loaded is not None
        assert loaded["p_value"] is None

    def test_rolling_cap(self, opt_store):
        for i in range(10):
            opt_store.save(_make_opt_result(best_score=float(i)), max_history=5)

        results = opt_store.list_results(limit=100)
        assert len(results) == 5
