from decimal import Decimal

import pytest

from src.core.models import (
    ExecutionStatus,
    Order,
    OrderOrigin,
    OrderType,
    TradeAction,
)
from src.execution.order_netting import OrderNettingBasket


@pytest.mark.unit
def test_order_netting_preserves_single_order_lineage():
    single_alpha = Order(
        id="ord_alpha_101",
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("10000.0"),
        reason="RSI Oversold Dip Buy",
        origin=OrderOrigin.TACTICAL_ALPHA,
        signal_id="sig_thyao_01",
        strategy_profile_id="strat_bist_mom",
        parameter_hash="sha256_hash_abc",
        status=ExecutionStatus.PENDING,
        order_type=OrderType.MARKET,
    )

    netted = OrderNettingBasket.net_orders([single_alpha], [])
    assert len(netted) == 1
    net_order = netted[0]

    assert net_order.asset_code == "THYAO"
    assert net_order.action == TradeAction.BUY
    assert net_order.amount == Decimal("10000.0")
    assert net_order.origin == OrderOrigin.TACTICAL_ALPHA
    assert net_order.signal_id == "sig_thyao_01"
    assert net_order.strategy_profile_id == "strat_bist_mom"
    assert net_order.parameter_hash == "sha256_hash_abc"
    assert net_order.parent_order_ids == ["ord_alpha_101"]


@pytest.mark.unit
def test_order_netting_opposing_orders_records_parent_ids_and_crossing_attribution():
    alpha_buy = Order(
        id="ord_alpha_buy_1",
        asset_code="KCHOL",
        action=TradeAction.BUY,
        amount=Decimal("15000.0"),
        reason="MACD Golden Cross",
        origin=OrderOrigin.TACTICAL_ALPHA,
        signal_id="sig_kchol_buy",
        strategy_profile_id="strat_kchol_alpha",
    )
    rebalance_sell = Order(
        id="ord_rebal_sell_1",
        asset_code="KCHOL",
        action=TradeAction.SELL,
        amount=Decimal("5000.0"),
        reason="Asset Class Drift Rebalance",
        origin=OrderOrigin.MODEL_REBALANCE,
    )

    netted = OrderNettingBasket.net_orders([alpha_buy], [rebalance_sell])
    assert len(netted) == 1
    net_order = netted[0]

    assert net_order.asset_code == "KCHOL"
    assert net_order.action == TradeAction.BUY
    assert net_order.amount == Decimal("10000.0")  # 15000 - 5000
    assert net_order.origin == OrderOrigin.NET_CONSOLIDATED
    assert set(net_order.parent_order_ids) == {"ord_alpha_buy_1", "ord_rebal_sell_1"}
    # Verify execution notes document internal crossing volume
    assert "Internal Crossing: 5000.00 TL" in net_order.execution_notes


@pytest.mark.unit
def test_order_netting_additive_same_direction_records_all_parents():
    alpha_buy_1 = Order(
        id="ord_a1",
        asset_code="GARAN",
        action=TradeAction.BUY,
        amount=Decimal("8000.0"),
        reason="Dip Buy",
        origin=OrderOrigin.TACTICAL_ALPHA,
    )
    rebalance_buy_2 = Order(
        id="ord_r2",
        asset_code="GARAN",
        action=TradeAction.BUY,
        amount=Decimal("4000.0"),
        reason="Target Allocation Inflow",
        origin=OrderOrigin.MODEL_REBALANCE,
    )

    netted = OrderNettingBasket.net_orders([alpha_buy_1], [rebalance_buy_2])
    assert len(netted) == 1
    net_order = netted[0]

    assert net_order.asset_code == "GARAN"
    assert net_order.action == TradeAction.BUY
    assert net_order.amount == Decimal("12000.0")
    assert net_order.origin == OrderOrigin.NET_CONSOLIDATED
    assert set(net_order.parent_order_ids) == {"ord_a1", "ord_r2"}
