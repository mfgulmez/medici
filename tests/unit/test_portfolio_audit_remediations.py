from decimal import Decimal
from datetime import datetime, UTC
import pytest

from src.core.models import AssetType, Holding, Order, PricePoint, Signal, SignalType, TradeAction
from src.core.taxonomy import TaxonomyRegistry
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.models import HoldingSummary, PortfolioSummary
from src.signals.models import SignalContext
from src.backtest.simulator import MockStorage


def test_negative_kelly_returns_zero_order():
    """Verify that negative Kelly fraction returns 0.0 allocation instead of clamping to positive order."""
    allocator = PortfolioAllocator(use_kelly=True)
    sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TEST_LOSS",
        action=TradeAction.BUY,
        confidence=90,
        message="Test loss",
        created_at=datetime.now(UTC),
    )
    
    # Create price history where losses drastically exceed wins (negative expectation)
    prices = []
    base_price = Decimal("100.0")
    for i in range(35):
        if i % 2 == 0:
            base_price *= Decimal("0.80")  # 20% loss
        else:
            base_price *= Decimal("1.01")  # 1% win
        prices.append(PricePoint(date=datetime.now(UTC).date(), price=base_price))

    ctx = SignalContext(
        asset_code="TEST_LOSS",
        asset_type=AssetType.EQUITY,
        current_price=base_price,
        cost_basis=Decimal("100.0"),
        price_history=prices,
    )

    summary = PortfolioSummary(
        total_value=Decimal("10000.0"),
        total_cost=Decimal("10000.0"),
        total_return=Decimal("0.0"),
        total_return_pct=0.0,
        holdings=[],
        allocation={},
    )

    orders = allocator.allocate([sig], summary, {"TEST_LOSS": ctx})
    assert len(orders) == 0, "Negative Kelly fraction should produce zero BUY orders"


def test_mock_storage_pending_settlement_tracking():
    """Verify that MockStorage tracks pending settlements without cash leakage."""
    storage = MockStorage()
    storage.save_pending_settlement(
        id="settle-1",
        trade_id="trade-1",
        asset_code="TI1",
        action="SELL",
        amount=Decimal("1500.00"),
        settlement_date="2026-08-15",
    )

    assert len(storage.get_pending_settlements()) == 1
    assert storage.get_pending_cash() == Decimal("1500.00")

    storage.settle_pending_settlement("settle-1")
    assert len(storage.get_pending_settlements()) == 0
    assert storage.get_pending_cash() == Decimal("0")


def test_taxonomy_stock_fund_stopaj_exemption():
    """Verify that stock-intensive funds have 0% stopaj rate per Turkish tax exemption."""
    for fund in ["TIE", "TTE", "AYA", "YAS", "HKH", "MAC"]:
        tax = TaxonomyRegistry.get(fund)
        assert tax.stopaj_rate == Decimal("0.00"), f"Fund {fund} should have 0% stopaj rate"
