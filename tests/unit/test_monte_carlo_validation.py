from datetime import date
from decimal import Decimal

from src.backtest.models import BacktestConfig, BacktestResult, DailySnapshot
from src.backtest.monte_carlo import MonteCarloValidator


def test_monte_carlo_shuffling_and_bootstrap():
    cfg = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 10),
        initial_capital=Decimal("100000.00"),
        risk_free_rate=0.40,
    )

    # 10 daily snapshots with simulated growth
    snapshots = [
        DailySnapshot(
            date=f"2026-01-{i:02d}",
            total_value=Decimal(str(100000 + i * 500)),
            cash=Decimal("10000.00"),
            holdings={},
            active_signals=0,
        )
        for i in range(1, 11)
    ]

    res = BacktestResult(
        config=cfg,
        final_value=Decimal("105000.00"),
        total_return_pct=5.0,
        cagr=0.25,
        sharpe_ratio=1.6,
        sortino_ratio=2.0,
        max_drawdown_pct=2.0,
        win_rate_pct=70.0,
        total_trades_executed=10,
        daily_snapshots=snapshots,
        trade_log=[],
    )

    validator = MonteCarloValidator(n_simulations=50, seed=42)

    # 1. Test Trade Shuffling
    shuffle_res = validator.shuffle_trades(res)
    assert shuffle_res.method == "trade_shuffling"
    assert shuffle_res.n_simulations == 50
    assert 0.0 <= shuffle_res.p_value <= 1.0
    assert shuffle_res.return_ci_lower <= shuffle_res.return_ci_upper
    assert isinstance(shuffle_res.is_statistically_significant, bool)

    # 2. Test Bootstrap
    boot_res = validator.bootstrap_returns(res)
    assert boot_res.method == "bootstrap"
    assert boot_res.n_simulations == 50
    assert 0.0 <= boot_res.p_value <= 1.0
    assert boot_res.sharpe_ci_lower <= boot_res.sharpe_ci_upper
