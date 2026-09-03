from datetime import UTC, date, datetime
from decimal import Decimal

import pytest

from src.core.models import (
    AssetTaxonomy,
    ShadowSnapshot,
    ShadowTrade,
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
    db_file = str(tmp_path / "test_strategy.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_strategy_profile_crud_and_activation(memory_db):
    adapter = memory_db
    repo = StrategyProfileRepository(adapter)

    profile1 = StrategyProfile(
        id="strat_defensive_01",
        name="Defensive Macro Plateau Profile",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.STAGED,
        source_study_id="opt_20260902_defensive",
        params={
            "rsi_oversold": 22,
            "dip_buy_atr_multiplier": 2.40,
            "profit_take_atr_multiplier": 4.60,
            "sma_short_period": 85,
            "sma_long_period": 165,
        },
        dsr_p_value=0.001,
        wfe=0.88,
        plateau_breadth=1.00,
        cliff_risk=0.02,
        created_at=datetime.now(UTC),
    )

    repo.save(profile1)

    fetched = repo.get_by_id("strat_defensive_01")
    assert fetched is not None
    assert fetched.name == "Defensive Macro Plateau Profile"
    assert fetched.status == StrategyProfileStatus.STAGED
    assert fetched.params["dip_buy_atr_multiplier"] == 2.40

    # Test activation: sets status=ACTIVE and sets promoted_at
    activated = repo.activate_profile("strat_defensive_01")
    assert activated is True

    active_profile = repo.get_active_by_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert active_profile is not None
    assert active_profile.id == "strat_defensive_01"
    assert active_profile.status == StrategyProfileStatus.ACTIVE
    assert active_profile.promoted_at is not None

    # Test secondary activation: archives previous active
    profile2 = StrategyProfile(
        id="strat_defensive_02",
        name="Defensive Macro Profile v2",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.STAGED,
        params={"rsi_oversold": 21, "dip_buy_atr_multiplier": 2.42},
        created_at=datetime.now(UTC),
    )
    repo.save(profile2)
    repo.activate_profile("strat_defensive_02")

    active_now = repo.get_active_by_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert active_now is not None
    assert active_now.id == "strat_defensive_02"

    old_profile = repo.get_by_id("strat_defensive_01")
    assert old_profile is not None
    assert old_profile.status == StrategyProfileStatus.ARCHIVED

    # Test rollback: restores immediately preceding ARCHIVED profile
    rolled_back = repo.rollback_profile(AssetTaxonomy.DEFENSIVE_MACRO)
    assert rolled_back is not None
    assert rolled_back.id == "strat_defensive_01"
    assert rolled_back.status == StrategyProfileStatus.ACTIVE

    # Test rollback when no archive exists on a fresh taxonomy (e.g. BIST_EQUITY)
    fresh_rollback = repo.rollback_profile(AssetTaxonomy.BIST_EQUITY)
    assert fresh_rollback is not None
    assert fresh_rollback.taxonomy == AssetTaxonomy.BIST_EQUITY
    assert fresh_rollback.status == StrategyProfileStatus.ACTIVE
    assert "Standart" in fresh_rollback.name



@pytest.mark.unit
def test_shadow_ledger_repository(memory_db):
    adapter = memory_db
    strat_repo = StrategyProfileRepository(adapter)
    repo = ShadowLedgerRepository(adapter)

    profile = StrategyProfile(
        id="strat_defensive_01",
        name="Defensive Macro Profile",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 22},
        created_at=datetime.now(UTC),
    )
    strat_repo.save(profile)

    snapshot = ShadowSnapshot(
        id="shadow_snap_01",
        profile_id="strat_defensive_01",
        snapshot_date=date(2026, 9, 2),
        portfolio_value=Decimal("102500.0"),
        cash_balance=Decimal("15000.0"),
        daily_return=0.0125,
        tracking_error=0.003,
        is_drift_detected=False,
    )
    repo.save_snapshot(snapshot)

    snaps = repo.get_snapshots("strat_defensive_01")
    assert len(snaps) == 1
    assert snaps[0].portfolio_value == Decimal("102500.0")

    trade = ShadowTrade(
        id="shadow_trade_01",
        profile_id="strat_defensive_01",
        trade_date=date(2026, 9, 2),
        asset_code="TIV",
        action="BUY",
        quantity=500.0,
        price=12.50,
        simulated_price=12.48,
        slippage_pct=0.0016,
        amount=6250.0,
    )
    repo.save_trade(trade)

    trades = repo.get_trades("strat_defensive_01")
    assert len(trades) == 1
    assert trades[0].asset_code == "TIV"
