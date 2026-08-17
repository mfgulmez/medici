from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import AllocationTarget, AssetType, Order, TradeAction
from src.portfolio.models import HoldingSummary
from src.portfolio.rebalancer import Rebalancer
from src.portfolio.risk_manager import RiskManager


@pytest.fixture
def sample_config():
    config = MagicMock()
    config.rebalance_drift_threshold = 0.05
    config.targets = [
        AllocationTarget(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            target_weight=0.50,
            min_weight=0.40,
            max_weight=0.60,
        ),
        AllocationTarget(
            asset_code="GOLD_FUND",
            asset_type=AssetType.GOLD,
            target_weight=0.30,
            min_weight=0.20,
            max_weight=0.40,
        ),
        AllocationTarget(
            asset_code="IPO_FUND",
            asset_type=AssetType.IPO,
            target_weight=0.20,
            min_weight=0.10,
            max_weight=0.30,
        ),
    ]
    return config


def test_rebalancer_effective_allocation_dict(sample_config):
    reb = Rebalancer(sample_config)
    res = reb.get_effective_allocation({"TIE": 0.5, "CASH": 0.2})
    assert res == {"TIE": 0.5, "CASH": 0.2}


def test_rebalancer_effective_allocation_summary(sample_config):
    reb = Rebalancer(sample_config)
    h1 = HoldingSummary(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("10"),
        cost_basis=Decimal("10"),
        current_price=Decimal("10"),
        current_value=Decimal("500"),
        pnl=Decimal("0"),
        pnl_pct=0.0,
        weight=0.5,
        net_pnl=Decimal("0"),
        net_pnl_pct=0.0,
    )
    h2 = HoldingSummary(
        asset_code="CASH_TR",
        asset_type=AssetType.CASH,
        quantity=Decimal("10"),
        cost_basis=Decimal("10"),
        current_price=Decimal("10"),
        current_value=Decimal("200"),
        pnl=Decimal("0"),
        pnl_pct=0.0,
        weight=0.2,
        net_pnl=Decimal("0"),
        net_pnl_pct=0.0,
    )
    h3 = HoldingSummary(
        asset_code="IPO1",
        asset_type=AssetType.IPO,
        quantity=Decimal("10"),
        cost_basis=Decimal("10"),
        current_price=Decimal("10"),
        current_value=Decimal("150"),
        pnl=Decimal("0"),
        pnl_pct=0.0,
        weight=0.15,
        net_pnl=Decimal("0"),
        net_pnl_pct=0.0,
    )
    h4 = HoldingSummary(
        asset_code="IPO2",
        asset_type=AssetType.IPO,
        quantity=Decimal("10"),
        cost_basis=Decimal("10"),
        current_price=Decimal("10"),
        current_value=Decimal("150"),
        pnl=Decimal("0"),
        pnl_pct=0.0,
        weight=0.15,
        net_pnl=Decimal("0"),
        net_pnl_pct=0.0,
    )

    summary = MagicMock()
    summary.holdings = [h1, h2, h3, h4]

    eff = reb.get_effective_allocation(summary)
    assert "CASH_TR" not in eff
    assert eff["TIE"] == 0.5
    assert eff["IPO_FUND"] == pytest.approx(0.30)


def test_rebalancer_check_drift_and_needs_rebalance(sample_config):
    reb = Rebalancer(sample_config)

    # Within drift threshold (0.05)
    summary_ok = {"TIE": 0.52, "GOLD_FUND": 0.29, "IPO_FUND": 0.19}
    drifts_ok = reb.check_drift(summary_ok)
    assert drifts_ok["TIE"] == pytest.approx(0.02)
    assert not reb.needs_rebalance(summary_ok)

    # Exceeds drift threshold (TIE is 0.60 -> drift +0.10)
    summary_drift = {
        "TIE": 0.60,
        "GOLD_FUND": 0.25,
        "IPO_FUND": 0.15,
        "UNTRACKED": 0.05,
    }
    drifts_drift = reb.check_drift(summary_drift)
    assert drifts_drift["TIE"] == pytest.approx(0.10)
    assert drifts_drift["UNTRACKED"] == 0.05
    assert reb.needs_rebalance(summary_drift)


def test_rebalancer_generate_orders(sample_config):
    """Test order generation with asset-class-aware non-target handling.

    XXX is a 3-char code classified as TEFAS_FUND by taxonomy (no target for that type),
    so it should still generate a SELL order.
    """
    reb = Rebalancer(sample_config)

    # TIE exceeds max_weight (0.60) -> 0.70 weight ($700 / $1000). Target 0.50 ($500). Should sell $200
    # GOLD_FUND below min_weight (0.20) -> 0.10 weight ($100 / $1000). Target 0.30 ($300). Should buy $200
    # XXX not in targets and its type (TEFAS_FUND) has no target -> 0.10 weight ($100). Should sell $100
    summary = {"TIE": 0.70, "GOLD_FUND": 0.10, "IPO_FUND": 0.10, "XXX": 0.10}

    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))
    assert len(orders) == 3

    sell_tie = next(o for o in orders if o.asset_code == "TIE")
    assert sell_tie.action == TradeAction.SELL
    assert sell_tie.amount == Decimal("200.00")
    assert "exceeds max" in sell_tie.reason

    buy_gold = next(o for o in orders if o.asset_code == "GOLD_FUND")
    assert buy_gold.action == TradeAction.BUY
    assert buy_gold.amount == Decimal("200.00")
    assert "below min" in buy_gold.reason

    sell_extra = next(o for o in orders if o.asset_code == "XXX")
    assert sell_extra.action == TradeAction.SELL
    assert sell_extra.amount == Decimal("100.00")
    assert "not in target" in sell_extra.reason


# ── NEW: Asset-Class-Aware Tests ──────────────────────────────────────


def test_same_type_non_target_no_sell(sample_config):
    """A non-target ticker whose asset TYPE has a target should NOT generate SELL.

    MAC is EQUITY (via taxonomy), TIE is EQUITY (via target config).
    EQUITY class has a target → MAC is acceptable → no SELL.
    """
    reb = Rebalancer(sample_config)

    # MAC is not in targets, but it's EQUITY type — same as TIE
    summary = {"TIE": 0.40, "MAC": 0.10, "GOLD_FUND": 0.30, "IPO_FUND": 0.20}

    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))

    # MAC should NOT have a SELL order — its type (EQUITY) is in target allocation
    mac_orders = [o for o in orders if o.asset_code == "MAC"]
    assert len(mac_orders) == 0, f"MAC should not have orders but got: {mac_orders}"

    # All weights are within bounds, so no orders at all
    assert len(orders) == 0


def test_unknown_type_generates_sell(sample_config):
    """An asset whose TYPE has no target should generate SELL.

    USD is classified as CURRENCY by taxonomy. No target for CURRENCY → should SELL.
    """
    reb = Rebalancer(sample_config)

    summary = {"TIE": 0.45, "GOLD_FUND": 0.30, "IPO_FUND": 0.15, "USD": 0.10}

    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))

    sell_usd = [o for o in orders if o.asset_code == "USD"]
    assert len(sell_usd) == 1
    assert sell_usd[0].action == TradeAction.SELL
    assert "not in target" in sell_usd[0].reason


def test_class_level_buy_guard():
    """BUY should be blocked when the asset CLASS total already exceeds class max.

    Scenario: TIE target is 50% with min 40%, max 60%.
    TIE is at 35% (below min 40%), but TI1 (also EQUITY) is at 25%.
    Total EQUITY class = 60% which equals class max.
    BUY for TIE should be blocked because EQUITY class is already at max.
    """
    config = MagicMock()
    config.rebalance_drift_threshold = 0.05
    config.targets = [
        AllocationTarget(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            target_weight=0.50,
            min_weight=0.40,
            max_weight=0.60,
        ),
        AllocationTarget(
            asset_code="GOLD_FUND",
            asset_type=AssetType.GOLD,
            target_weight=0.50,
            min_weight=0.40,
            max_weight=0.60,
        ),
    ]

    reb = Rebalancer(config)

    # TIE at 35% (below min 40%), MAC at 30% (EQUITY non-target)
    # Total EQUITY = 65% > class max 60%
    summary = {"TIE": 0.35, "MAC": 0.30, "GOLD_FUND": 0.35}

    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))

    # BUY TIE should be blocked because EQUITY class total (65%) > max (60%)
    buy_tie = [
        o for o in orders if o.asset_code == "TIE" and o.action == TradeAction.BUY
    ]
    assert len(buy_tie) == 0, (
        f"BUY TIE should be blocked by class guard but got: {buy_tie}"
    )

    # MAC should NOT have SELL — EQUITY class has target
    mac_sell = [
        o for o in orders if o.asset_code == "MAC" and o.action == TradeAction.SELL
    ]
    assert len(mac_sell) == 0


def test_class_targets_aggregation():
    """When multiple tickers share the same asset type, class targets aggregate correctly.

    BULL regime example: TTE (25%) + TIE (20%) = 45% EQUITY total.
    """
    config = MagicMock()
    config.rebalance_drift_threshold = 0.05
    config.targets = [
        AllocationTarget(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            target_weight=0.25,
            min_weight=0.15,
            max_weight=0.35,
        ),
        AllocationTarget(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            target_weight=0.20,
            min_weight=0.10,
            max_weight=0.30,
        ),
        AllocationTarget(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            target_weight=0.15,
            min_weight=0.10,
            max_weight=0.20,
        ),
        AllocationTarget(
            asset_code="IPO_FUND",
            asset_type=AssetType.IPO,
            target_weight=0.40,
            min_weight=0.30,
            max_weight=0.50,
        ),
    ]

    reb = Rebalancer(config)
    class_targets = reb._get_class_targets()

    assert AssetType.EQUITY in class_targets
    assert class_targets[AssetType.EQUITY]["target_weight"] == pytest.approx(0.45)
    assert class_targets[AssetType.EQUITY]["min_weight"] == pytest.approx(0.25)
    assert class_targets[AssetType.EQUITY]["max_weight"] == pytest.approx(0.65)
    assert len(class_targets[AssetType.EQUITY]["preferred_tickers"]) == 2

    assert class_targets[AssetType.MONEY_MARKET]["target_weight"] == pytest.approx(0.15)


def test_type_map_priority():
    """Target allocation asset_type should override taxonomy classification.

    AFA is classified as EQUITY by taxonomy, but config says FOREIGN_EQUITY.
    The type_map should use the config value (AllocationTarget).
    """
    config = MagicMock()
    config.rebalance_drift_threshold = 0.05
    config.targets = [
        AllocationTarget(
            asset_code="TIE",
            asset_type=AssetType.EQUITY,
            target_weight=0.50,
            min_weight=0.40,
            max_weight=0.60,
        ),
        AllocationTarget(
            asset_code="AFA",
            asset_type=AssetType.FOREIGN_EQUITY,
            target_weight=0.50,
            min_weight=0.40,
            max_weight=0.60,
        ),
    ]

    reb = Rebalancer(config)

    effective = {"TIE": 0.50, "AFA": 0.50}
    type_map = reb._build_type_map(effective)

    # AFA should be FOREIGN_EQUITY (from config), not EQUITY (from taxonomy)
    assert type_map["AFA"] == AssetType.FOREIGN_EQUITY
    assert type_map["TIE"] == AssetType.EQUITY


def test_rebalancer_synthetic_ipo_fund_no_buy_order(sample_config):
    """Synthetic/event-driven target (IPO_FUND) should NOT generate a BUY order when underweight."""
    reb = Rebalancer(sample_config)

    # TIE (55%) within 40-60%, GOLD_FUND (35%) within 20-40%, IPO_FUND (0%) below min 10%
    summary = {"TIE": 0.55, "GOLD_FUND": 0.35, "IPO_FUND": 0.0}

    # Drift is correctly detected for allocation tracking
    drifts = reb.check_drift(summary)
    assert drifts["IPO_FUND"] == pytest.approx(-0.20)

    # But generate_rebalance_orders must NOT emit a BUY order for IPO_FUND
    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))
    ipo_orders = [o for o in orders if o.asset_code == "IPO_FUND"]
    assert len(ipo_orders) == 0, (
        f"IPO_FUND should not have rebalance orders but got: {ipo_orders}"
    )
    assert len(orders) == 0


def test_rebalancer_mixed_targets_only_generates_tradable_orders():
    """When tradable assets drift alongside IPO_FUND, only tradable assets get orders."""
    config = MagicMock()
    config.rebalance_drift_threshold = 0.05
    config.targets = [
        AllocationTarget(
            asset_code="TTE",
            asset_type=AssetType.EQUITY,
            target_weight=0.40,
            min_weight=0.30,
            max_weight=0.50,
        ),
        AllocationTarget(
            asset_code="TIV",
            asset_type=AssetType.MONEY_MARKET,
            target_weight=0.40,
            min_weight=0.30,
            max_weight=0.50,
        ),
        AllocationTarget(
            asset_code="IPO_FUND",
            asset_type=AssetType.IPO,
            target_weight=0.20,
            min_weight=0.10,
            max_weight=0.30,
        ),
    ]
    reb = Rebalancer(config)

    # TTE at 20% (below min 30%), TIV at 80% (above max 50%), IPO at 0%
    summary = {"TTE": 0.20, "TIV": 0.80, "IPO_FUND": 0.0}

    orders = reb.generate_rebalance_orders(summary, total_value=Decimal("1000.00"))

    # Must contain SELL TIV and BUY TTE, but NEVER IPO_FUND
    order_codes = {o.asset_code for o in orders}
    assert "IPO_FUND" not in order_codes
    assert "TTE" in order_codes
    assert "TIV" in order_codes

    buy_tte = next(o for o in orders if o.asset_code == "TTE")
    assert buy_tte.action == TradeAction.BUY
    assert buy_tte.amount == Decimal("200.00")

    sell_tiv = next(o for o in orders if o.asset_code == "TIV")
    assert sell_tiv.action == TradeAction.SELL
    assert sell_tiv.amount == Decimal("400.00")


# ── Existing Risk Manager Tests (unchanged) ──────────────────────────


def test_risk_manager_zero_total_value():
    rm = RiskManager(max_asset_weight=0.15)
    summary = MagicMock()
    summary.total_value = Decimal("0")
    summary.allocation = {}

    order = Order(
        asset_code="TIE", action=TradeAction.BUY, amount=Decimal("100"), reason="Test"
    )
    res = rm.filter_orders([order], summary)
    assert res == [order]
    assert res[0].amount == Decimal("100")


def test_risk_manager_sell_orders_allowed():
    rm = RiskManager(max_asset_weight=0.15)
    summary = MagicMock()
    summary.total_value = Decimal("1000")
    summary.allocation = {"TIE": 0.20}  # already above max

    order = Order(
        asset_code="TIE",
        action=TradeAction.SELL,
        amount=Decimal("100"),
        reason="Sell test",
    )
    res = rm.filter_orders([order], summary)
    assert len(res) == 1
    assert res[0].amount == Decimal("100")


def test_risk_manager_buy_downsize():
    rm = RiskManager(max_asset_weight=0.20)  # max 20%
    summary = MagicMock()
    summary.total_value = Decimal("1000.00")
    summary.allocation = {"TIE": 0.15}  # currently 15% ($150)

    # Order to buy $100 (10%), which would make it 25% ($250). Max allowed is 20% ($200), so can only buy $50 (5%)
    order = Order(
        asset_code="TIE",
        action=TradeAction.BUY,
        amount=Decimal("100.00"),
        reason="Buy dip",
    )
    res = rm.filter_orders([order], summary)

    assert len(res) == 1
    assert res[0].amount == Decimal("50.00")
    assert "DOWNSIZED by RiskManager" in res[0].reason


def test_risk_manager_buy_rejected():
    rm = RiskManager(max_asset_weight=0.20)
    summary = MagicMock()
    summary.total_value = Decimal("1000.00")
    summary.allocation = {"TIE": 0.25}  # already at 25% (above 20% max)

    order = Order(
        asset_code="TIE",
        action=TradeAction.BUY,
        amount=Decimal("50.00"),
        reason="Buy more",
    )
    res = rm.filter_orders([order], summary)

    assert len(res) == 0  # Order amount became 0, filtered out
    assert "REJECTED by RiskManager" in order.reason
    assert order.amount == Decimal("0")


def test_risk_manager_multiple_buys_cumulative():
    rm = RiskManager(max_asset_weight=0.20)
    summary = MagicMock()
    summary.total_value = Decimal("1000.00")
    summary.allocation = {"TIE": 0.10}  # currently 10%

    o1 = Order(
        asset_code="TIE",
        action=TradeAction.BUY,
        amount=Decimal("50.00"),
        reason="Buy 1",
    )  # +5% -> 15%
    o2 = Order(
        asset_code="TIE",
        action=TradeAction.BUY,
        amount=Decimal("100.00"),
        reason="Buy 2",
    )  # +10% -> would be 25%, downsized to +5% ($50)

    res = rm.filter_orders([o1, o2], summary)
    assert len(res) == 2
    assert res[0].amount == Decimal("50.00")
    assert res[1].amount == Decimal("50.00")
    assert "DOWNSIZED" in res[1].reason
