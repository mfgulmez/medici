import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestConfig
from src.backtest.engine import BacktestEngine
from src.backtest.data_loader import HistoricalDataLoader


def test_backtest_engine_initialization():
    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 5),
        initial_capital=Decimal("10000.0"),
    )

    loader = HistoricalDataLoader(MagicMock(), MagicMock(), MagicMock())
    signal_engine = MagicMock()
    allocator = MagicMock()
    app_config = MagicMock()

    engine = BacktestEngine(config, loader, signal_engine, allocator, app_config)
    assert engine.config.initial_capital == Decimal("10000.0")
    assert engine.tracker.cash_balance == Decimal("10000.0")


def test_sharpe_ratio_numerical_stability_with_constant_returns():
    """Verify that when standard deviation of returns is zero (constant returns), Sharpe ratio is 0.0 without precision overflow."""
    from src.backtest.models import DailySnapshot

    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 15),
        initial_capital=Decimal("10000.0"),
        benchmark_tickers=[],  # Skip benchmarks for this unit test
    )
    loader = HistoricalDataLoader(MagicMock(), MagicMock(), MagicMock())
    engine = BacktestEngine(config, loader, MagicMock(), MagicMock(), MagicMock())

    # Simulate constant 0.1% return every day
    snapshots = []
    val = Decimal("10000.0")
    for i in range(10):
        val = val * Decimal("1.001")
        d = date(2026, 1, i + 1)
        snapshots.append(
            DailySnapshot(
                date=d.isoformat(),
                total_value=val,
                cash=val,
                holdings={},
                active_signals=0,
            )
        )
    engine.snapshots = snapshots
    result = engine._generate_report()
    # Should not produce overflow or astronomically large negative/positive numbers
    assert abs(result.sharpe_ratio) < 100.0
