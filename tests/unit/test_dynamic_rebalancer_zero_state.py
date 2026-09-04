from decimal import Decimal

import pytest

from src.core.config import PortfolioConfig, default_regime_targets
from src.core.models import AssetType, ModelPortfolio
from src.portfolio.models import HoldingSummary, PortfolioSummary
from src.portfolio.rebalancer import Rebalancer


@pytest.fixture
def sample_portfolio_summary() -> PortfolioSummary:
    holdings = [
        HoldingSummary(
            asset_code="THYAO",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("100"),
            cost_basis=Decimal("300"),
            current_price=Decimal("320"),
            current_value=Decimal("32000"),
            pnl=Decimal("2000"),
            pnl_pct=0.0667,
            weight=0.64,
        ),
        HoldingSummary(
            asset_code="GLD",
            asset_type=AssetType.GOLD,
            quantity=Decimal("10"),
            cost_basis=Decimal("1800"),
            current_price=Decimal("1800"),
            current_value=Decimal("18000"),
            pnl=Decimal("0"),
            pnl_pct=0.0,
            weight=0.36,
        ),
    ]
    return PortfolioSummary(
        total_value=Decimal("50000"),
        total_cost=Decimal("48000"),
        total_return=Decimal("2000"),
        total_return_pct=0.0417,
        holdings=holdings,
        allocation={"THYAO": 0.64, "GLD": 0.36},
        cash_balance=Decimal("0"),
    )


@pytest.mark.unit
def test_zero_state_drift_invariance(
    sample_portfolio_summary: PortfolioSummary,
) -> None:
    # 1. Rebalancer with default empty config
    rebalancer_empty_config = Rebalancer(config=PortfolioConfig())
    assert rebalancer_empty_config.check_drift(sample_portfolio_summary) == {}
    assert rebalancer_empty_config.needs_rebalance(sample_portfolio_summary) is False
    assert (
        rebalancer_empty_config.generate_rebalance_orders(sample_portfolio_summary)
        == []
    )

    # 2. Rebalancer with no args
    rebalancer_none = Rebalancer()
    assert rebalancer_none.check_drift(sample_portfolio_summary) == {}
    assert rebalancer_none.needs_rebalance(sample_portfolio_summary) is False
    assert rebalancer_none.generate_rebalance_orders(sample_portfolio_summary) == []

    # 3. Rebalancer with empty ModelPortfolio
    empty_mp = ModelPortfolio(id="empty", name="Empty MP")
    rebalancer_empty_mp = Rebalancer(model_portfolio=empty_mp)
    assert rebalancer_empty_mp.check_drift(sample_portfolio_summary) == {}
    assert rebalancer_empty_mp.needs_rebalance(sample_portfolio_summary) is False
    assert rebalancer_empty_mp.generate_rebalance_orders(sample_portfolio_summary) == []


@pytest.mark.unit
def test_rebalancer_with_dynamic_model_portfolio(
    sample_portfolio_summary: PortfolioSummary,
) -> None:
    mp = ModelPortfolio(
        id="mp_custom_01",
        name="Balanced Custom",
        taxonomy_bounds={
            "EQUITY_GROWTH": {"min_weight": 0.30, "max_weight": 0.50},
            "PRECIOUS_METALS": {"min_weight": 0.40, "max_weight": 0.60},
        },
        asset_weights={
            "THYAO": {
                "target_weight": 0.40,
                "min_weight": 0.35,
                "max_weight": 0.45,
                "asset_type": "EQUITY",
            },
            "GLD": {
                "target_weight": 0.60,
                "min_weight": 0.55,
                "max_weight": 0.65,
                "asset_type": "GOLD",
            },
        },
        rebalance_drift_threshold=0.05,
        is_active=True,
    )

    rebalancer = Rebalancer(model_portfolio=mp)

    # THYAO is at 0.64 (target 0.40, max 0.45 -> overweight)
    # GLD is at 0.36 (target 0.60, min 0.55 -> underweight)
    assert rebalancer.needs_rebalance(sample_portfolio_summary) is True

    drifts = rebalancer.check_drift(sample_portfolio_summary)
    assert pytest.approx(drifts["THYAO"], 0.001) == 0.24
    assert pytest.approx(drifts["GLD"], 0.001) == -0.24

    orders = rebalancer.generate_rebalance_orders(sample_portfolio_summary)
    assert len(orders) == 2

    sell_order = next(o for o in orders if o.asset_code == "THYAO")
    assert sell_order.action.value == "SELL"
    # Target value = 50000 * 0.40 = 20000, current = 32000 -> amount = 12000
    assert sell_order.amount == Decimal("12000")

    buy_order = next(o for o in orders if o.asset_code == "GLD")
    assert buy_order.action.value == "BUY"
    # Target value = 50000 * 0.60 = 30000, current = 18000 -> amount = 12000
    assert buy_order.amount == Decimal("12000")


@pytest.mark.unit
def test_rebalancer_backward_compatibility_with_legacy_targets(
    sample_portfolio_summary: PortfolioSummary,
) -> None:
    config = PortfolioConfig(regime_targets=default_regime_targets())
    rebalancer = Rebalancer(config=config)

    # Legacy default NEUTRAL targets: TIV, TIE, AFA, GLD, IPO_FUND
    assert len(rebalancer._targets) > 0
    drifts = rebalancer.check_drift(sample_portfolio_summary)
    assert "TIV" in drifts
    assert "GLD" in drifts


@pytest.mark.unit
def test_settings_json_zero_state_drift_invariance(
    sample_portfolio_summary: PortfolioSummary,
) -> None:
    from src.core.config import load_config

    config = load_config("config/settings.json")
    # Verify settings.json does not leak legacy regime targets into live runtime
    assert config.portfolio.regime_targets == {}
    assert config.portfolio.targets == []

    rebalancer = Rebalancer(config=config.portfolio)
    assert rebalancer.check_drift(sample_portfolio_summary) == {}
    assert rebalancer.needs_rebalance(sample_portfolio_summary) is False
    assert rebalancer.generate_rebalance_orders(sample_portfolio_summary) == []

