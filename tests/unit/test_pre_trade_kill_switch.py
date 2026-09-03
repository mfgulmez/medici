from decimal import Decimal

import pytest

from src.core.models import (
    CircuitBreakerConfig,
    CircuitBreakerStatus,
    Order,
    TradeAction,
)
from src.portfolio.kill_switch import KillSwitchManager
from src.portfolio.models import PortfolioSummary
from src.portfolio.risk_manager import RiskManager


@pytest.mark.unit
def test_kill_switch_manager_atomic_state():
    ks = KillSwitchManager()
    assert ks.is_tripped() is False

    ks.trip(reason="Market liquidity shock", tripped_by="test_admin")
    assert ks.is_tripped() is True
    state = ks.get_state()
    assert state.is_tripped is True
    assert state.reason == "Market liquidity shock"
    assert state.tripped_by == "test_admin"

    ks.reset()
    assert ks.is_tripped() is False


@pytest.mark.unit
def test_risk_manager_pre_trade_kill_switch_and_circuit_breaker():
    ks = KillSwitchManager()
    risk_mgr = RiskManager(
        max_asset_weight=0.25,
        kill_switch=ks,
        circuit_breaker_config=CircuitBreakerConfig(
            enabled=True,
            max_trailing_drawdown_pct=5.0,
        ),
    )

    summary = PortfolioSummary(
        total_value=Decimal("100000.0"),
        total_cost=Decimal("100000.0"),
        total_return=Decimal("0.0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
        cash_balance=Decimal("20000.0"),
    )

    buy_order = Order(
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("10000.0"),
        reason="Test Buy Signal",
    )

    # 1. Normal state: BUY order allowed
    val_orders = risk_mgr.validate_orders([buy_order], summary)
    assert len(val_orders) == 1

    # 2. Trip Kill-Switch: BUY order blocked
    ks.trip(reason="Emergency stop")
    blocked_orders = risk_mgr.validate_orders([buy_order], summary)
    assert len(blocked_orders) == 0

    ks.reset()

    # 3. Trailing Drawdown Circuit Breaker: Set peak equity at 100k, drop portfolio to 94k (-6% DD)
    risk_mgr.peak_portfolio_value = Decimal("100000.0")
    dd_summary = PortfolioSummary(
        total_value=Decimal("94000.0"),
        total_cost=Decimal("100000.0"),
        total_return=Decimal("-6000.0"),
        total_return_pct=-6.0,
        holdings=[],
        allocation={},
        cash_balance=Decimal("20000.0"),
    )
    cb_blocked = risk_mgr.validate_orders([buy_order], dd_summary)
    assert len(cb_blocked) == 0
    assert (
        risk_mgr.circuit_breaker_status == CircuitBreakerStatus.CIRCUIT_BREAKER_ACTIVE
    )
