import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
    OptimizationResult,
)
from src.backtest.engine import BacktestEngine
from src.backtest.walk_forward import WalkForwardAnalyzer


def create_mock_engine(start_date=date(2025, 1, 1), end_date=date(2025, 12, 31)):
    config = BacktestConfig(
        start_date=start_date, end_date=end_date, initial_capital=Decimal("10000.0")
    )
    engine = MagicMock(spec=BacktestEngine)
    engine.config = config

    # Mock backtest run return
    mock_res = BacktestResult(
        config=config,
        total_return_pct=5.0,
        sharpe_ratio=1.5,
        sortino_ratio=2.0,
        calmar_ratio=1.8,
        max_drawdown_pct=2.0,
        total_trades_executed=4,
        final_value=Decimal("10500.0"),
        daily_snapshots=[
            DailySnapshot(
                date="2025-05-31",
                total_value=Decimal("10500.0"),
                cash=Decimal("500.0"),
                holdings={},
                active_signals=0,
            )
        ],
    )
    engine.run.return_value = mock_res
    return engine


def test_walk_forward_analyzer_preset_initialization():
    engine = create_mock_engine()
    analyzer = WalkForwardAnalyzer(engine)

    assert analyzer.train_months == 4
    assert analyzer.test_months == 1


def test_walk_forward_run_standard_preset():
    engine = create_mock_engine(date(2025, 1, 1), date(2025, 7, 31))
    mock_optimizer = MagicMock()
    mock_optimizer.clone.return_value = mock_optimizer

    # Mock optimize to return a dummy OptimizationResult
    mock_opt_res = OptimizationResult(
        best_params={"rsi_oversold": 30},
        best_score=1.5,
        objective="sharpe",
        method="grid",
        total_combinations_tested=5,
        execution_time_seconds=0.1,
        all_results=[
            {
                "params": {"rsi_oversold": 30},
                "score": 1.5,
                "return_pct": 10.0,
                "sharpe": 1.5,
            }
        ],
    )
    mock_optimizer.optimize.return_value = mock_opt_res
    mock_optimizer.create_engine_with_params.return_value = engine

    analyzer = WalkForwardAnalyzer(
        engine, optimizer=mock_optimizer, train_months=4, test_months=1
    )
    res = analyzer.run(
        funds=["TIE", "IPB"],
        param_grid={"rsi_oversold": [25, 30]},
        preset="turkey_standard",
    )

    assert res.preset_name == "turkey_standard"
    assert res.train_months == 4
    assert res.test_months == 1
    assert len(res.windows) > 0
    assert res.wfe > 0.0
    assert isinstance(res.is_robust, bool)


def test_walk_forward_run_multi_preset():
    engine = create_mock_engine(date(2025, 1, 1), date(2025, 12, 31))
    mock_optimizer = MagicMock()
    mock_optimizer.clone.return_value = mock_optimizer

    mock_opt_res = OptimizationResult(
        best_params={"rsi_oversold": 30},
        best_score=1.5,
        objective="sharpe",
        method="grid",
        total_combinations_tested=5,
        execution_time_seconds=0.1,
        all_results=[
            {
                "params": {"rsi_oversold": 30},
                "score": 1.5,
                "return_pct": 10.0,
                "sharpe": 1.5,
            }
        ],
    )
    mock_optimizer.optimize.return_value = mock_opt_res
    mock_optimizer.create_engine_with_params.return_value = engine

    analyzer = WalkForwardAnalyzer(engine, optimizer=mock_optimizer)
    results = analyzer.run_multi_preset(
        funds=["TIE"],
        param_grid={"rsi_oversold": [25]},
        presets=["turkey_standard", "turkey_aggressive"],
    )

    assert "turkey_standard" in results
    assert "turkey_aggressive" in results
    assert results["turkey_standard"].train_months == 4
    assert results["turkey_aggressive"].train_months == 3


def test_walk_forward_result_aliases():
    engine = create_mock_engine(date(2025, 1, 1), date(2025, 7, 31))
    mock_optimizer = MagicMock()
    mock_optimizer.clone.return_value = mock_optimizer
    mock_opt_res = OptimizationResult(
        best_params={"rsi_oversold": 30},
        best_score=1.5,
        objective="sharpe",
        method="grid",
        total_combinations_tested=5,
        execution_time_seconds=0.1,
        all_results=[
            {
                "params": {"rsi_oversold": 30},
                "score": 1.5,
                "return_pct": 10.0,
                "sharpe": 1.5,
            }
        ],
    )
    mock_optimizer.optimize.return_value = mock_opt_res
    mock_optimizer.create_engine_with_params.return_value = engine
    analyzer = WalkForwardAnalyzer(
        engine, optimizer=mock_optimizer, train_months=4, test_months=1
    )
    res = analyzer.run(
        funds=["TIE"], param_grid={"rsi_oversold": [30]}, preset="turkey_standard"
    )
    assert res.wfe_ratio == res.wfe
    assert res.in_sample_return_pct == res.avg_is_return_pct
    assert res.out_of_sample_return_pct == res.avg_oos_return_pct
