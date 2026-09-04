from decimal import Decimal

import pytest

from src.core.models import (
    AssetType,
    ExecutionStatus,
    ModelPortfolio,
    Order,
    TradeAction,
)
from src.portfolio.allocator import PortfolioAllocator, TacticalStrategicBlender
from src.portfolio.models import HoldingSummary, PortfolioSummary


@pytest.mark.unit
def test_export_to_model_portfolio() -> None:
    weights = {
        "GLD": 0.40,
        "THYAO": 0.30,
        "TIV": 0.30,
    }
    bounds = {
        "EQUITY": {"min_weight": 0.20, "max_weight": 0.40},
        "GOLD": {"min_weight": 0.30, "max_weight": 0.50},
        "MONEY_MARKET": {"min_weight": 0.20, "max_weight": 0.40},
    }

    mp = PortfolioAllocator.export_to_model_portfolio(
        name="HRP Defensive 2026",
        asset_weights=weights,
        taxonomy_bounds=bounds,
        drift_threshold=0.04,
        source_study_id="study_hrp_001",
    )

    assert mp.name == "HRP Defensive 2026"
    assert mp.source_study_id == "study_hrp_001"
    assert mp.rebalance_drift_threshold == 0.04
    assert mp.is_active is False
    assert "GLD" in mp.asset_weights
    assert mp.asset_weights["GLD"]["target_weight"] == 0.40
    assert mp.asset_weights["GLD"]["min_weight"] == pytest.approx(0.36)
    assert mp.asset_weights["GLD"]["max_weight"] == pytest.approx(0.44)
    assert mp.asset_weights["GLD"]["asset_type"] == "GOLD"
    assert mp.taxonomy_bounds == bounds


@pytest.mark.unit
def test_tactical_strategic_blender_with_model_portfolio() -> None:
    mp = ModelPortfolio(
        id="mp_macro_01",
        name="Blender Macro Envelope",
        taxonomy_bounds={
            "EQUITY": {"min_weight": 0.10, "max_weight": 0.40},
            "GOLD": {"min_weight": 0.10, "max_weight": 0.30},
        },
    )

    blender = TacticalStrategicBlender(model_portfolio=mp)

    # Portfolio: Total 100,000 TL, GOLD is 35,000 (35% > 30% max -> overweight), EQUITY is 20,000 (20% <= 40% max)
    holdings = [
        HoldingSummary(
            asset_code="GLD",
            asset_type=AssetType.GOLD,
            quantity=Decimal("10"),
            cost_basis=Decimal("3500"),
            current_price=Decimal("3500"),
            current_value=Decimal("35000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.35,
        ),
        HoldingSummary(
            asset_code="THYAO",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("100"),
            cost_basis=Decimal("200"),
            current_price=Decimal("200"),
            current_value=Decimal("20000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.20,
        ),
    ]
    summary = PortfolioSummary(
        total_value=Decimal("100000"),
        total_cost=Decimal("55000"),
        total_return=Decimal("0"),
        total_return_pct=0.0,
        holdings=holdings,
        allocation={"GLD": 0.35, "THYAO": 0.20},
        cash_balance=Decimal("45000"),
    )

    # Order 1: BUY GLD (overweight class) without liquidation -> suppressed
    # Order 2: BUY THYAO (under-limit class) -> accepted
    orders = [
        Order(
            asset_code="GLD",
            action=TradeAction.BUY,
            amount=Decimal("5000"),
            reason="Dip Buy",
        ),
        Order(
            asset_code="THYAO",
            action=TradeAction.BUY,
            amount=Decimal("5000"),
            reason="SMA Crossover",
        ),
    ]

    blended = blender.blend_orders(orders, summary)
    assert len(blended) == 2

    gld_order = next(o for o in blended if o.asset_code == "GLD")
    assert gld_order.status == ExecutionStatus.REJECTED
    assert "Suppressed" in gld_order.execution_notes

    thyao_order = next(o for o in blended if o.asset_code == "THYAO")
    assert thyao_order.status == ExecutionStatus.PENDING
