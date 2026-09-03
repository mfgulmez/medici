from decimal import Decimal

import pytest

from src.core.models import AssetType
from src.core.taxonomy import AssetTaxonomy, TaxonomyRegistry
from src.portfolio.risk_manager import RiskManager


@pytest.mark.unit
def test_risk_manager_trailing_stop_on_arbitrary_variable_fund(monkeypatch):
    # Register an arbitrary variable fund "NEW_VAR_FUND" in TaxonomyRegistry
    custom_tax = AssetTaxonomy(
        asset_type=AssetType.TEFAS_FUND,
        valor_buy_days=1,
        valor_sell_days=2,
        stopaj_rate=Decimal("0.10"),
        industry_sector="VARIABLE",
        is_high_beta_variable=True,
    )
    monkeypatch.setattr(
        TaxonomyRegistry,
        "get",
        lambda code: (
            custom_tax
            if code == "NEW_VAR"
            else TaxonomyRegistry._registry.get(AssetType.TEFAS_FUND)
        ),
    )

    rm = RiskManager()

    # Price drops 4% from peak (peak=100, current=96)
    res = rm.evaluate_exit_guardrails(
        asset_code="NEW_VAR",
        current_price=Decimal("96.0"),
        entry_price=Decimal("98.0"),
        peak_price=Decimal("100.0"),
    )

    assert res.should_exit is True
    assert res.exit_type == "TRAILING_STOP"
    assert res.current_loss_pct >= 4.0
