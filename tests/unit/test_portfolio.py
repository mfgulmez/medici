import pytest
from decimal import Decimal
from datetime import date, datetime

from src.core.models import (
    Signal,
    SignalType,
    TradeAction,
    AssetType,
    PricePoint,
    Order,
)
from src.portfolio.models import PortfolioSummary, HoldingSummary
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.risk_manager import RiskManager
from src.signals.models import SignalContext


def test_portfolio_allocator_buy():
    allocator = PortfolioAllocator(base_allocation_pct=0.05, atr_period=1)

    # 2 days of history to allow ATR calculation of length 1 (since it needs prev close)
    # Day 1: close 10
    # Day 2: close 11, high 12, low 10 -> TR = max(12-10, 12-10, 10-10) = 2.
    # So ATR = 2.0. Volatility = 2 / 11 = ~18%. Baseline = 2%. risk_multiplier = 2/18 = 1/9.
    history = [
        PricePoint(
            date=date(2026, 1, 1),
            price=Decimal("10.00"),
            high=Decimal("10.00"),
            low=Decimal("10.00"),
        ),
        PricePoint(
            date=date(2026, 1, 2),
            price=Decimal("11.00"),
            high=Decimal("12.00"),
            low=Decimal("10.00"),
        ),
    ]

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("11.00"),
        cost_basis=Decimal("10.00"),
        price_history=history,
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=100,
        message="Test",
        created_at=datetime.now(),
    )

    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("0"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
    )

    orders = allocator.allocate([sig], summary, {"TIE": ctx})

    assert len(orders) == 1
    order = orders[0]
    assert order.action == TradeAction.BUY
    assert order.asset_code == "TIE"
    # Base budget for 100 confidence = 5%. 100,000 * 0.05 = 5000.
    # Risk multiplier limits it down.
    # Let's check it's >= minimum (1%). 1% of 100000 = 1000.
    assert order.amount == Decimal("1000.0")


def test_risk_manager_filter():
    rm = RiskManager(max_asset_weight=0.15)

    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("0"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={"TIE": 0.10},  # already has 10%
    )

    # Try to buy 10,000 (10%) more. Total would be 20%, exceeds 15% max.
    orders = [
        Order(
            asset_code="TIE",
            action=TradeAction.BUY,
            amount=Decimal("10000"),
            reason="Buy",
        )
    ]

    filtered = rm.filter_orders(orders, summary)

    assert len(filtered) == 1
    # Should be downsized to 5% (5,000)
    assert filtered[0].amount == Decimal("5000.0")
    assert "DOWNSIZED" in filtered[0].reason
