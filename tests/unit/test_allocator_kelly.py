import pytest
from decimal import Decimal
from datetime import date
from src.core.models import (
    Signal,
    TradeAction,
    SignalType,
    AssetType,
    PricePoint,
    Order,
)
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.models import PortfolioSummary
from src.signals.models import SignalContext


def test_kelly_fraction():
    allocator = PortfolioAllocator(use_kelly=True)
    from datetime import datetime

    signal = Signal(
        asset_code="TEST",
        action=TradeAction.BUY,
        signal_type=SignalType.RSI,
        confidence=100,
        message="Test",
        created_at=datetime.now(),
    )

    prices = [PricePoint(date(2020, 1, 1), Decimal("100.0"))]
    current = 100.0
    for _ in range(20):
        current *= 1.02
        prices.append(PricePoint(date(2020, 1, 1), Decimal(str(current))))
    for _ in range(10):
        current *= 0.99
        prices.append(PricePoint(date(2020, 1, 1), Decimal(str(current))))

    fraction = allocator._kelly_fraction(signal, prices)
    assert fraction == 0.10


def test_kelly_insufficient_data():
    allocator = PortfolioAllocator(use_kelly=True)
    from datetime import datetime

    signal = Signal(
        asset_code="TEST",
        action=TradeAction.BUY,
        signal_type=SignalType.RSI,
        confidence=100,
        message="Test",
        created_at=datetime.now(),
    )
    prices = [PricePoint(date(2020, 1, 1), Decimal("100.0"))] * 10

    fraction = allocator._kelly_fraction(signal, prices)
    assert fraction == 0.05


def test_allocator_use_kelly():
    allocator = PortfolioAllocator(use_kelly=True)
    from datetime import datetime

    signal = Signal(
        asset_code="TEST",
        action=TradeAction.BUY,
        signal_type=SignalType.RSI,
        confidence=100,
        message="Test",
        created_at=datetime.now(),
    )
    summary = PortfolioSummary(
        total_value=Decimal("10000.0"),
        total_cost=Decimal("10000.0"),
        total_return=Decimal("0.0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
    )

    prices = [PricePoint(date(2020, 1, 1), Decimal("100.0"))] * 35

    contexts = {
        "TEST": SignalContext(
            asset_code="TEST",
            asset_type=AssetType.EQUITY,
            current_price=Decimal("100.0"),
            price_history=prices,
        )
    }

    orders = allocator.allocate([signal], summary, contexts)
    assert len(orders) == 1
    assert orders[0].amount == Decimal("500.0")  # 5% of 10000


def test_allocator_backward_compat():
    allocator = PortfolioAllocator(use_kelly=False, min_order_amount_tl=100.0)
    from datetime import datetime

    signal = Signal(
        asset_code="TEST",
        action=TradeAction.BUY,
        signal_type=SignalType.RSI,
        confidence=50,
        message="Test",
        created_at=datetime.now(),
    )  # 50% confidence -> 2.5%
    summary = PortfolioSummary(
        total_value=Decimal("10000.0"),
        total_cost=Decimal("10000.0"),
        total_return=Decimal("0.0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
    )

    prices = [PricePoint(date(2020, 1, 1), Decimal("100.0"))] * 35

    contexts = {
        "TEST": SignalContext(
            asset_code="TEST",
            asset_type=AssetType.EQUITY,
            current_price=Decimal("100.0"),
            price_history=prices,
        )
    }

    orders = allocator.allocate([signal], summary, contexts)
    assert len(orders) == 1
    assert orders[0].amount == Decimal("250.0")  # 2.5% of 10000
