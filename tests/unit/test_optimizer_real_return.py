from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.models import BacktestConfig, BacktestResult
from src.backtest.optimizer import StrategyOptimizer


def test_optimizer_get_objective_score_real_return():
    optimizer = StrategyOptimizer(base_engine=MagicMock(), data_loader=MagicMock())

    cfg = BacktestConfig(start_date="2023-01-01", end_date="2024-01-01")
    res = BacktestResult(
        config=cfg,
        final_value=Decimal("120000.0"),
        total_return_pct=20.0,
        real_total_return_pct=5.5,
        real_cagr=0.055,
        cagr=0.20,
        max_drawdown_pct=5.0,
        sharpe_ratio=1.5,
        daily_snapshots=[],
        total_trades_executed=15,
    )

    score_nom = optimizer._get_objective_score(res, "return")
    assert score_nom == 20.0

    score_real = optimizer._get_objective_score(res, "real_return")
    assert score_real == 5.5

    score_cagr = optimizer._get_objective_score(res, "real_cagr")
    assert pytest.approx(score_cagr, rel=1e-4) == 5.5


def test_optimizer_candidate_record_includes_real_metrics():
    optimizer = StrategyOptimizer(base_engine=MagicMock(), data_loader=MagicMock())
    cfg = BacktestConfig(start_date="2023-01-01", end_date="2024-01-01")
    res = BacktestResult(
        config=cfg,
        final_value=Decimal("120000.0"),
        total_return_pct=20.0,
        real_total_return_pct=5.5,
        real_cagr=0.055,
        cagr=0.20,
        max_drawdown_pct=5.0,
        sharpe_ratio=1.5,
        daily_snapshots=[],
        total_trades_executed=15,
    )

    rec = optimizer._build_candidate_record({"rsi_oversold": 25}, 5.5, res)
    assert rec["params"] == {"rsi_oversold": 25}
    assert rec["score"] == 5.5
    assert rec["real_total_return_pct"] == 5.5
    assert rec["real_cagr"] == 0.055
