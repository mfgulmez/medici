import math
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.models import BacktestConfig, BacktestResult
from src.backtest.optimizer import StrategyOptimizer


def make_dummy_config() -> BacktestConfig:
    return BacktestConfig(
        start_date=date(2023, 1, 1),
        end_date=date(2023, 12, 31),
        initial_capital=Decimal("100000.0"),
    )


def test_optimizer_objective_scoring_and_shrinkage():
    mock_engine = MagicMock()
    optimizer = StrategyOptimizer(mock_engine)

    # 1. 0 trades -> returns -999.0
    res_0_trades = BacktestResult(
        config=make_dummy_config(),
        initial_capital=Decimal("100000.0"),
        final_value=Decimal("100000.0"),
        total_return_pct=0.0,
        cagr=0.0,
        sharpe_ratio=1.5,
        max_drawdown_pct=0.05,
        total_trades_executed=0,
        daily_snapshots=[],
    )
    assert optimizer._get_objective_score(res_0_trades, "sharpe") == -999.0

    # 2. 5 trades with Sharpe 2.0 -> shrinkage penalty sqrt(5/10) = 0.7071 -> 1.4142
    res_5_trades = BacktestResult(
        config=make_dummy_config(),
        initial_capital=Decimal("100000.0"),
        final_value=Decimal("110000.0"),
        total_return_pct=10.0,
        cagr=0.10,
        sharpe_ratio=2.0,
        sortino_ratio=3.0,
        calmar_ratio=2.5,
        profit_factor=2.2,
        pure_trading_return_pct=8.0,
        max_drawdown_pct=0.04,
        total_trades_executed=5,
        daily_snapshots=[],
    )
    expected_shrinkage = math.sqrt(5 / 10.0)

    score_sharpe = optimizer._get_objective_score(res_5_trades, "sharpe")
    assert pytest.approx(score_sharpe, rel=1e-3) == 2.0 * expected_shrinkage

    score_sortino = optimizer._get_objective_score(res_5_trades, "sortino")
    assert pytest.approx(score_sortino, rel=1e-3) == 3.0 * expected_shrinkage

    score_calmar = optimizer._get_objective_score(res_5_trades, "calmar")
    assert pytest.approx(score_calmar, rel=1e-3) == 2.5 * expected_shrinkage

    score_pf = optimizer._get_objective_score(res_5_trades, "profit_factor")
    assert pytest.approx(score_pf, rel=1e-3) == 2.2 * expected_shrinkage

    score_pure_alpha = optimizer._get_objective_score(res_5_trades, "pure_alpha")
    assert pytest.approx(score_pure_alpha, rel=1e-3) == 8.0 * expected_shrinkage


def test_optimizer_objective_scoring_full_sample():
    mock_engine = MagicMock()
    optimizer = StrategyOptimizer(mock_engine)

    # 20 trades -> full score (no shrinkage penalty)
    res_20_trades = BacktestResult(
        config=make_dummy_config(),
        initial_capital=Decimal("100000.0"),
        final_value=Decimal("125000.0"),
        total_return_pct=25.0,
        cagr=0.25,
        sharpe_ratio=1.8,
        sortino_ratio=2.6,
        calmar_ratio=3.1,
        profit_factor=2.5,
        pure_trading_return_pct=22.0,
        max_drawdown_pct=0.08,
        total_trades_executed=20,
        daily_snapshots=[],
    )
    assert optimizer._get_objective_score(res_20_trades, "sharpe") == 1.8
    assert optimizer._get_objective_score(res_20_trades, "sortino") == 2.6
    assert optimizer._get_objective_score(res_20_trades, "calmar") == 3.1
    assert optimizer._get_objective_score(res_20_trades, "profit_factor") == 2.5
    assert optimizer._get_objective_score(res_20_trades, "pure_alpha") == 22.0
