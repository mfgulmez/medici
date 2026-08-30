from datetime import datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.core.models import AssetType, Signal, SignalType, TradeAction
from src.portfolio.allocator import PortfolioAllocator
from src.portfolio.models import HoldingSummary, PortfolioSummary
from src.signals.models import SignalContext


def test_allocator_buy_and_sell_branches():
    allocator = PortfolioAllocator(base_allocation_pct=0.05, min_allocation_pct=0.01)

    holding = HoldingSummary(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("200"),
        current_price=Decimal("250"),
        current_value=Decimal("25000"),
        pnl=Decimal("5000"),
        pnl_pct=0.25,
        weight=1.0,
        net_pnl=Decimal("5000"),
        net_pnl_pct=0.25,
        buy_valor_days=1,
        sell_valor_days=2,
        stopaj_rate=0.0,
    )

    summary = PortfolioSummary(
        total_value=Decimal("25000"),
        total_cost=Decimal("20000"),
        total_return=Decimal("5000"),
        total_return_pct=0.25,
        holdings=[holding],
        allocation={"THYAO": 1.0},
        cash_balance=Decimal("1000"),
        pending_cash=Decimal("0"),
    )

    sig_sell = Signal(
        signal_type=SignalType.PROFIT_TAKE,
        asset_code="THYAO",
        action=TradeAction.SELL,
        confidence=80,
        message="Profit take triggered",
        created_at=datetime.now(),
        quantity_ratio=Decimal("0.25"),
    )

    sig_buy = Signal(
        signal_type=SignalType.SMA_CROSSOVER,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=90,
        message="Momentum buy triggered",
        created_at=datetime.now(),
    )

    # Must provide non-empty price_history so allocator doesn't skip
    mock_point = MagicMock()
    mock_point.price = Decimal("250")
    mock_point.high = Decimal("255")
    mock_point.low = Decimal("245")

    mock_point_buy = MagicMock()
    mock_point_buy.price = Decimal("15")
    mock_point_buy.high = Decimal("16")
    mock_point_buy.low = Decimal("14")

    ctx_sell = SignalContext(
        asset_code="THYAO",
        current_price=Decimal("250"),
        price_history=[mock_point, mock_point],
    )
    ctx_buy = SignalContext(
        asset_code="TIE",
        current_price=Decimal("15"),
        price_history=[mock_point_buy, mock_point_buy],
    )

    orders = allocator.allocate(
        [sig_sell, sig_buy], summary, {"THYAO": ctx_sell, "TIE": ctx_buy}
    )
    assert len(orders) == 2
    assert orders[0].action == TradeAction.SELL
    assert orders[0].amount == Decimal("25000") * Decimal("0.25")
    assert orders[1].action == TradeAction.BUY
