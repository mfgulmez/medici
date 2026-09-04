from decimal import Decimal

from src.core.models import Order, TradeAction
from src.execution.order_netting import OrderNettingBasket


def test_order_netting_opposite_directions_partial_offset():
    """Alpha BUY 1000 TL + Rebalance SELL 600 TL -> Net BUY 400 TL."""
    alpha_order = Order(
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("1000"),
        reason="Alpha Dip Buy",
    )
    rebalance_order = Order(
        asset_code="THYAO",
        action=TradeAction.SELL,
        amount=Decimal("600"),
        reason="Drift Rebalance Sell",
    )

    netted = OrderNettingBasket.net_orders([alpha_order], [rebalance_order])
    assert len(netted) == 1
    assert netted[0].asset_code == "THYAO"
    assert netted[0].action == TradeAction.BUY
    assert netted[0].amount == Decimal("400")
    assert "Netting" in netted[0].execution_notes


def test_order_netting_opposite_directions_complete_offset():
    """Alpha BUY 500 TL + Rebalance SELL 500 TL -> Suppressed (0 Net order)."""
    alpha_order = Order(
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("500"),
        reason="Alpha Buy",
    )
    rebalance_order = Order(
        asset_code="THYAO",
        action=TradeAction.SELL,
        amount=Decimal("500"),
        reason="Rebalance Sell",
    )

    netted = OrderNettingBasket.net_orders([alpha_order], [rebalance_order])
    assert len(netted) == 0


def test_order_netting_same_directions_additive_consolidation():
    """Alpha BUY 300 TL + Rebalance BUY 200 TL -> Net BUY 500 TL."""
    alpha_order = Order(
        asset_code="BIMAS",
        action=TradeAction.BUY,
        amount=Decimal("300"),
        reason="Alpha Buy",
    )
    rebalance_order = Order(
        asset_code="BIMAS",
        action=TradeAction.BUY,
        amount=Decimal("200"),
        reason="Rebalance Buy",
    )

    netted = OrderNettingBasket.net_orders([alpha_order], [rebalance_order])
    assert len(netted) == 1
    assert netted[0].asset_code == "BIMAS"
    assert netted[0].action == TradeAction.BUY
    assert netted[0].amount == Decimal("500")


def test_order_netting_multi_asset_disjoint_and_overlapping():
    """Processes multiple assets with both overlapping and non-overlapping orders."""
    alpha_orders = [
        Order(
            asset_code="THYAO",
            action=TradeAction.BUY,
            amount=Decimal("1000"),
            reason="Alpha",
        ),
        Order(
            asset_code="ASELS",
            action=TradeAction.BUY,
            amount=Decimal("500"),
            reason="Alpha",
        ),
    ]
    rebalance_orders = [
        Order(
            asset_code="THYAO",
            action=TradeAction.SELL,
            amount=Decimal("400"),
            reason="Reb",
        ),
        Order(
            asset_code="KCHOL",
            action=TradeAction.SELL,
            amount=Decimal("700"),
            reason="Reb",
        ),
    ]

    netted = OrderNettingBasket.net_orders(alpha_orders, rebalance_orders)
    assert len(netted) == 3

    by_ticker = {o.asset_code: o for o in netted}
    assert by_ticker["THYAO"].action == TradeAction.BUY
    assert by_ticker["THYAO"].amount == Decimal("600")

    assert by_ticker["ASELS"].action == TradeAction.BUY
    assert by_ticker["ASELS"].amount == Decimal("500")

    assert by_ticker["KCHOL"].action == TradeAction.SELL
    assert by_ticker["KCHOL"].amount == Decimal("700")
