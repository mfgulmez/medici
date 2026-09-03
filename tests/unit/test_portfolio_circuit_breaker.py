from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.core.models import (
    CircuitBreakerConfig,
    CircuitBreakerStatus,
)


@pytest.mark.unit
def test_portfolio_circuit_breaker_trigger_and_lockout():
    config = BacktestConfig(
        start_date=date(2026, 1, 1),
        end_date=date(2026, 1, 20),
        initial_capital=Decimal("100000.0"),
    )
    cb_config = CircuitBreakerConfig(
        enabled=True,
        max_trailing_drawdown_pct=5.0,
        lockout_days=10,
    )

    data_loader = MagicMock()
    engine = BacktestEngine(
        config=config,
        data_loader=data_loader,
        signal_engine=MagicMock(),
        allocator=MagicMock(),
        app_config=MagicMock(),
    )

    engine.circuit_breaker_config = cb_config

    # Set initial peak equity at 100,000
    engine.peak_portfolio_equity = Decimal("100000.0")

    # Drop equity to 94,000 (-6.0% drawdown, exceeds 5% threshold)
    current_val = Decimal("94000.0")
    curr_date = date(2026, 1, 5)

    triggered = engine._check_portfolio_circuit_breaker(curr_date, current_val)
    assert triggered is True
    assert engine.circuit_breaker_status == CircuitBreakerStatus.CIRCUIT_BREAKER_ACTIVE
    assert engine.circuit_breaker_lockout_until == date(2026, 1, 15)

    # During lockout, signal evaluations are blocked
    is_blocked = engine._is_circuit_breaker_locked_out(date(2026, 1, 10))
    assert is_blocked is True

    # After lockout expires, state cools down / returns to normal
    is_blocked_after = engine._is_circuit_breaker_locked_out(date(2026, 1, 16))
    assert is_blocked_after is False
