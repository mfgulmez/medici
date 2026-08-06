import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.models import BacktestConfig, BacktestResult, DailySnapshot
from src.backtest.monte_carlo import MonteCarloValidator, NoisyDataLoader
from src.backtest.data_loader import HistoricalDataLoader


def create_dummy_backtest_result():
    config = BacktestConfig(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 1, 15),
        initial_capital=Decimal("10000.0"),
        risk_free_rate=0.425,
    )

    # Create 15 snapshots with varying returns
    snapshots = []
    val = Decimal("10000.0")
    returns = [
        0.01,
        -0.005,
        0.02,
        0.01,
        -0.01,
        0.015,
        -0.002,
        0.008,
        0.01,
        -0.005,
        0.012,
        0.005,
        -0.008,
        0.015,
    ]

    snapshots.append(
        DailySnapshot(
            date="2025-01-01", total_value=val, cash=val, holdings={}, active_signals=0
        )
    )
    for i, r in enumerate(returns):
        val = val * Decimal(str(1.0 + r))
        snapshots.append(
            DailySnapshot(
                date=f"2025-01-{i + 2:02d}",
                total_value=val,
                cash=val,
                holdings={},
                active_signals=0,
            )
        )

    return BacktestResult(
        config=config,
        total_return_pct=5.0,
        sharpe_ratio=1.5,
        sortino_ratio=2.0,
        calmar_ratio=1.8,
        max_drawdown_pct=2.0,
        total_trades_executed=4,
        final_value=val,
        daily_snapshots=snapshots,
    )


def test_monte_carlo_validator_init():
    validator = MonteCarloValidator(n_simulations=500, confidence_level=0.99)
    assert validator.n_simulations == 500
    assert validator.confidence_level == 0.99


def test_shuffle_trades():
    res = create_dummy_backtest_result()
    validator = MonteCarloValidator(n_simulations=100, confidence_level=0.95, seed=42)
    mc_res = validator.shuffle_trades(res)

    assert mc_res.method == "trade_shuffling"
    assert mc_res.n_simulations == 100
    assert mc_res.confidence_level == 0.95
    assert mc_res.return_ci_lower <= mc_res.return_median <= mc_res.return_ci_upper
    assert 0.0 <= mc_res.p_value <= 1.0
    assert isinstance(mc_res.is_statistically_significant, bool)


def test_bootstrap_returns():
    res = create_dummy_backtest_result()
    validator = MonteCarloValidator(n_simulations=100, confidence_level=0.95, seed=42)
    mc_res = validator.bootstrap_returns(res)

    assert mc_res.method == "bootstrap"
    assert mc_res.n_simulations == 100
    assert mc_res.return_ci_lower <= mc_res.return_ci_upper
    assert 0.0 <= mc_res.p_value <= 1.0


def test_noisy_data_loader():
    mock_base = MagicMock(spec=HistoricalDataLoader)
    mock_base.get_price.side_effect = lambda code, dt: (
        Decimal("100.00") if dt == date(2025, 1, 1) else Decimal("102.00")
    )

    noisy = NoisyDataLoader(mock_base, noise_std=0.01, seed=42)
    p1 = noisy.get_price("TIE", date(2025, 1, 1))
    p2 = noisy.get_price("TIE", date(2025, 1, 2))

    assert p1 > Decimal("0")
    assert p2 > Decimal("0")
    # Due to noise, prices should differ slightly from clean prices most of the time
    assert isinstance(p1, Decimal)
    assert p1 != Decimal("100.00") or p2 != Decimal("102.00")


def test_validator_validate_wrapper():
    res = create_dummy_backtest_result()
    validator = MonteCarloValidator(n_simulations=50, confidence_level=0.95, seed=42)
    mc_res = validator.validate(res)
    assert mc_res.method == "trade_shuffling"
    assert mc_res.n_simulations == 50
    assert 0.0 <= mc_res.p_value <= 1.0
    assert mc_res.max_drawdown_ci_upper == mc_res.max_dd_ci_upper
