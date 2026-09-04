from decimal import Decimal

import pytest

from src.core.models import (
    AssetTaxonomy,
    ExecutionStatus,
    Order,
    OrderOrigin,
    OrderType,
    ShadowHolding,
    StrategyProfile,
    StrategyProfileStatus,
    TradeAction,
)


@pytest.mark.unit
def test_order_provenance_defaults():
    order = Order(
        asset_code="THYAO",
        action=TradeAction.BUY,
        amount=Decimal("15000.0"),
        reason="RSI Mean Reversion Oversold",
    )
    assert order.origin == OrderOrigin.TACTICAL_ALPHA
    assert order.signal_id is None
    assert order.strategy_profile_id is None
    assert order.parameter_hash == ""
    assert order.parent_order_ids == []
    assert order.status == ExecutionStatus.PENDING
    assert order.order_type == OrderType.MARKET


@pytest.mark.unit
def test_order_provenance_explicit_assignment():
    order = Order(
        asset_code="ASELS",
        action=TradeAction.SELL,
        amount=Decimal("5000.0"),
        reason="Model Portfolio Drift Rebalance",
        origin=OrderOrigin.MODEL_REBALANCE,
        signal_id="sig_12345",
        strategy_profile_id="strat_profile_asels",
        parameter_hash="a1b2c3d4e5f6",
        parent_order_ids=["ord_p1", "ord_p2"],
    )
    assert order.origin == OrderOrigin.MODEL_REBALANCE
    assert order.signal_id == "sig_12345"
    assert order.strategy_profile_id == "strat_profile_asels"
    assert order.parameter_hash == "a1b2c3d4e5f6"
    assert order.parent_order_ids == ["ord_p1", "ord_p2"]


@pytest.mark.unit
def test_strategy_profile_baseline_daily_returns_default():
    profile = StrategyProfile(
        id="strat_test_01",
        name="Test Profile",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 25},
    )
    assert profile.baseline_daily_returns == []


@pytest.mark.unit
def test_shadow_holding_instantiation():
    from datetime import UTC, datetime

    now = datetime.now(UTC)
    holding = ShadowHolding(
        profile_id="strat_staged_01",
        asset_code="AKBNK",
        quantity=Decimal("150.0"),
        cost_basis=Decimal("55.20"),
        updated_at=now,
    )
    assert holding.profile_id == "strat_staged_01"
    assert holding.asset_code == "AKBNK"
    assert holding.quantity == Decimal("150.0")
    assert holding.cost_basis == Decimal("55.20")
    assert holding.updated_at == now
