from datetime import date
from decimal import Decimal

from src.core.models import AssetType, Signal, SignalType, TradeAction
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.models import HoldingSummary, PortfolioSummary


def test_allocator_partial_profit_ratio():
    allocator = PortfolioAllocator()

    # 100 shares of BIMAS worth 10,000 TL total
    summary = PortfolioSummary(
        total_value=Decimal("100000.0"),
        total_cost=Decimal("98000.0"),
        total_return=Decimal("2000.0"),
        total_return_pct=0.02,
        cash_balance=Decimal("90000.0"),
        holdings=[
            HoldingSummary(
                asset_code="BIMAS",
                asset_type=AssetType.EQUITY,
                quantity=Decimal("100"),
                cost_basis=Decimal("80.0"),
                current_price=Decimal("100.0"),
                current_value=Decimal("10000.0"),
                pnl=Decimal("2000.0"),
                pnl_pct=0.25,
                weight=0.10,
            )
        ],
        allocation={},
    )

    # Signal with 50% profit take ratio
    sig = Signal(
        signal_type=SignalType.PROFIT_TAKE,
        asset_code="BIMAS",
        action=TradeAction.SELL,
        confidence=70,
        message="Profit take",
        created_at=date(2023, 1, 1),
        quantity_ratio=Decimal("0.50"),
    )

    orders = allocator.allocate([sig], summary, contexts={})
    assert len(orders) == 1
    assert orders[0].asset_code == "BIMAS"
    assert orders[0].action == TradeAction.SELL
    # Amount should be 50% of 10,000 TL = 5,000 TL
    assert orders[0].amount == Decimal("5000.0")


def test_allocator_full_exit_ratio():
    allocator = PortfolioAllocator()

    summary = PortfolioSummary(
        total_value=Decimal("100000.0"),
        total_cost=Decimal("99000.0"),
        total_return=Decimal("1000.0"),
        total_return_pct=0.01,
        cash_balance=Decimal("90000.0"),
        holdings=[
            HoldingSummary(
                asset_code="FROTO",
                asset_type=AssetType.EQUITY,
                quantity=Decimal("50"),
                cost_basis=Decimal("100.0"),
                current_price=Decimal("120.0"),
                current_value=Decimal("6000.0"),
                pnl=Decimal("1000.0"),
                pnl_pct=0.20,
                weight=0.06,
            )
        ],
        allocation={},
    )

    sig = Signal(
        signal_type=SignalType.STOP_LOSS,
        asset_code="FROTO",
        action=TradeAction.SELL,
        confidence=90,
        message="Stop loss",
        created_at=date(2023, 1, 1),
        quantity_ratio=Decimal("1.0"),
    )

    orders = allocator.allocate([sig], summary, contexts={})
    assert len(orders) == 1
    assert orders[0].amount == Decimal("6000.0")
