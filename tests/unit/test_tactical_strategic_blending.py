from decimal import Decimal

from src.core.models import AssetType, ExecutionStatus, Order, TradeAction
from src.portfolio.allocator import TacticalStrategicBlender
from src.portfolio.models import HoldingSummary, PortfolioSummary


def test_tactical_buy_in_overweight_class_is_suppressed_from_cash():
    """Verify that a tactical BUY order in an overweight asset class is rejected from unallocated cash."""
    blender = TacticalStrategicBlender()

    # Portfolio with 35% EQUITY holding (max limit is 30%)
    holdings = [
        HoldingSummary(
            asset_code="THYAO",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("100"),
            cost_basis=Decimal("100"),
            current_price=Decimal("350"),
            current_value=Decimal("35000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.35,
        ),
        HoldingSummary(
            asset_code="PPF",
            asset_type=AssetType.MONEY_MARKET,
            quantity=Decimal("65000"),
            cost_basis=Decimal("1"),
            current_price=Decimal("1"),
            current_value=Decimal("65000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.65,
        ),
    ]
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("100000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=holdings,
        allocation={"THYAO": 0.35, "PPF": 0.65},
    )

    class_targets = {
        AssetType.EQUITY: {
            "target_weight": 0.25,
            "min_weight": 0.15,
            "max_weight": 0.30,
        },
        AssetType.MONEY_MARKET: {
            "target_weight": 0.75,
            "min_weight": 0.50,
            "max_weight": 0.85,
        },
    }

    # Tactical BUY order on another equity (e.g. BIMAS)
    buy_order = Order(
        asset_code="BIMAS",
        action=TradeAction.BUY,
        amount=Decimal("5000"),
        reason="Alpha Dip Buy",
    )

    blended = blender.blend_orders([buy_order], summary, class_targets=class_targets)
    assert len(blended) == 1
    assert blended[0].status == ExecutionStatus.REJECTED
    assert "Macro asset class overweight" in blended[0].execution_notes


def test_tactical_buy_in_overweight_class_allowed_via_within_class_rotation():
    """Verify that a tactical BUY in an overweight class is allowed if funded by a SELL in the same class."""
    blender = TacticalStrategicBlender()

    holdings = [
        HoldingSummary(
            asset_code="THYAO",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("100"),
            cost_basis=Decimal("100"),
            current_price=Decimal("350"),
            current_value=Decimal("35000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.35,
        ),
    ]
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("100000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=holdings,
        allocation={"THYAO": 0.35},
    )

    class_targets = {
        AssetType.EQUITY: {
            "target_weight": 0.25,
            "min_weight": 0.15,
            "max_weight": 0.30,
        },
    }

    # Rotation: SELL 5000 TL of THYAO and BUY 5000 TL of BIMAS
    sell_order = Order(
        asset_code="THYAO",
        action=TradeAction.SELL,
        amount=Decimal("5000"),
        reason="Take Profit Rotation",
    )
    buy_order = Order(
        asset_code="BIMAS",
        action=TradeAction.BUY,
        amount=Decimal("5000"),
        reason="Alpha Dip Buy",
    )

    blended = blender.blend_orders(
        [sell_order, buy_order], summary, class_targets=class_targets
    )
    assert len(blended) == 2
    # Both should be approved
    assert blended[0].status == ExecutionStatus.PENDING
    assert blended[1].status == ExecutionStatus.PENDING
    assert "Within-Class Rotation" in blended[1].execution_notes


def test_tactical_buy_in_underweight_class_is_approved():
    """Verify that a tactical BUY in an underweight asset class is permitted."""
    blender = TacticalStrategicBlender()

    # Portfolio with only 5% Gold (target 15%, min 10%)
    holdings = [
        HoldingSummary(
            asset_code="GLDTR",
            asset_type=AssetType.GOLD,
            quantity=Decimal("50"),
            cost_basis=Decimal("100"),
            current_price=Decimal("100"),
            current_value=Decimal("5000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.05,
        ),
    ]
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("100000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=holdings,
        allocation={"GLDTR": 0.05},
    )

    class_targets = {
        AssetType.GOLD: {"target_weight": 0.15, "min_weight": 0.10, "max_weight": 0.25},
    }

    buy_order = Order(
        asset_code="GLDTR",
        action=TradeAction.BUY,
        amount=Decimal("10000"),
        reason="Gold Trend Follow",
    )

    blended = blender.blend_orders([buy_order], summary, class_targets=class_targets)
    assert len(blended) == 1
    assert blended[0].status == ExecutionStatus.PENDING
