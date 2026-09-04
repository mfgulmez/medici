from datetime import UTC, datetime
from decimal import Decimal

import pytest

from src.core.models import (
    AssetTaxonomy,
    ShadowHolding,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import (
    ShadowLedgerRepository,
    StrategyProfileRepository,
)


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_shadow_holdings.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_strategy_profile_baseline_daily_returns_persistence(memory_db):
    adapter = memory_db
    profile_repo = StrategyProfileRepository(adapter)

    sample_returns = [0.012, -0.005, 0.008, 0.015, -0.002]
    profile = StrategyProfile(
        id="strat_profile_returns_01",
        name="Equity Momentum Profile",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 20},
        baseline_daily_returns=sample_returns,
        created_at=datetime.now(UTC),
    )

    profile_repo.save(profile)

    fetched = profile_repo.get_by_id("strat_profile_returns_01")
    assert fetched is not None
    assert fetched.baseline_daily_returns == sample_returns

    # Verify fallback when row has empty or NULL baseline returns
    profile_no_returns = StrategyProfile(
        id="strat_profile_no_returns_02",
        name="Legacy Profile",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.STAGED,
        params={},
        created_at=datetime.now(UTC),
    )
    profile_repo.save(profile_no_returns)

    fetched_legacy = profile_repo.get_by_id("strat_profile_no_returns_02")
    assert fetched_legacy is not None
    assert fetched_legacy.baseline_daily_returns == []


@pytest.mark.unit
def test_shadow_holdings_crud(memory_db):
    adapter = memory_db
    profile_repo = StrategyProfileRepository(adapter)
    shadow_repo = ShadowLedgerRepository(adapter)

    # First save a parent strategy profile for foreign key compliance
    profile = StrategyProfile(
        id="strat_shadow_parent_01",
        name="Shadow Parent",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.STAGED,
        params={},
        created_at=datetime.now(UTC),
    )
    profile_repo.save(profile)

    # Initially empty
    holdings = shadow_repo.get_shadow_holdings("strat_shadow_parent_01")
    assert holdings == []

    # Insert two holdings
    now = datetime.now(UTC)
    h1 = ShadowHolding(
        profile_id="strat_shadow_parent_01",
        asset_code="THYAO",
        quantity=Decimal("100"),
        cost_basis=Decimal("305.50"),
        updated_at=now,
    )
    h2 = ShadowHolding(
        profile_id="strat_shadow_parent_01",
        asset_code="BIMAS",
        quantity=Decimal("50"),
        cost_basis=Decimal("480.00"),
        updated_at=now,
    )
    shadow_repo.save_shadow_holding(h1)
    shadow_repo.save_shadow_holding(h2)

    holdings = shadow_repo.get_shadow_holdings("strat_shadow_parent_01")
    assert len(holdings) == 2
    codes = {h.asset_code for h in holdings}
    assert codes == {"THYAO", "BIMAS"}

    # Update holding quantity (UPSERT)
    h1_updated = ShadowHolding(
        profile_id="strat_shadow_parent_01",
        asset_code="THYAO",
        quantity=Decimal("150"),
        cost_basis=Decimal("310.00"),
        updated_at=datetime.now(UTC),
    )
    shadow_repo.save_shadow_holding(h1_updated)
    holdings_after = shadow_repo.get_shadow_holdings("strat_shadow_parent_01")
    assert len(holdings_after) == 2
    thyao_holding = next(h for h in holdings_after if h.asset_code == "THYAO")
    assert thyao_holding.quantity == Decimal("150")
    assert thyao_holding.cost_basis == Decimal("310.00")

    # Delete holding
    deleted = shadow_repo.delete_shadow_holding("strat_shadow_parent_01", "BIMAS")
    assert deleted is True
    holdings_final = shadow_repo.get_shadow_holdings("strat_shadow_parent_01")
    assert len(holdings_final) == 1
    assert holdings_final[0].asset_code == "THYAO"
