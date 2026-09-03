import time
from datetime import UTC, datetime, timedelta

import pytest

from src.core.models import AssetTaxonomy, StrategyProfile, StrategyProfileStatus
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.profile_provider import DatabaseStrategyProfileProvider


@pytest.fixture
def test_repo(tmp_path):
    db_file = str(tmp_path / "test_ttl.db")
    adapter = SQLiteAdapter(db_file)
    return StrategyProfileRepository(adapter)


@pytest.mark.unit
def test_profile_provider_cache_hit_and_ttl_expiration(test_repo, monkeypatch):
    repo = test_repo
    base_dt = datetime.now(UTC)

    # 1. Save an active profile
    p1 = StrategyProfile(
        id="strat_v1",
        name="BIST Active V1",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 25, "dip_buy_atr_multiplier": 2.1},
        created_at=base_dt,
        promoted_at=base_dt,
    )
    repo.save(p1)

    provider = DatabaseStrategyProfileProvider(repo, cache_ttl_seconds=60.0)

    current_fake_time = 1000.0
    monkeypatch.setattr(time, "time", lambda: current_fake_time)

    # First fetch: loads from DB
    res1 = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert res1 is not None
    assert res1.id == "strat_v1"
    assert res1.params["rsi_oversold"] == 25

    # Save V2 with newer timestamp
    p2 = StrategyProfile(
        id="strat_v2",
        name="BIST Active V2",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 18, "dip_buy_atr_multiplier": 3.0},
        created_at=base_dt + timedelta(minutes=5),
        promoted_at=base_dt + timedelta(minutes=5),
    )
    repo.save(p2)

    # Advance time by 30 seconds (< 60s TTL) -> should return cached V1
    current_fake_time = 1030.0
    res2 = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert res2 is not None
    assert res2.id == "strat_v1"
    assert res2.params["rsi_oversold"] == 25

    # Advance time by 61 seconds (Total: 1061.0 > 60s TTL) -> should expire and return V2
    current_fake_time = 1061.0
    res3 = provider.get_profile_for_taxonomy(AssetTaxonomy.BIST_EQUITY)
    assert res3 is not None
    assert res3.id == "strat_v2"
    assert res3.params["rsi_oversold"] == 18


@pytest.mark.unit
def test_explicit_cache_invalidation_and_taxonomy_invalidation(test_repo):
    repo = test_repo
    base_dt = datetime.now(UTC)

    p1 = StrategyProfile(
        id="strat_v1",
        name="Defensive Active V1",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 20},
        created_at=base_dt,
        promoted_at=base_dt,
    )
    repo.save(p1)

    provider = DatabaseStrategyProfileProvider(repo, cache_ttl_seconds=60.0)

    # Cache p1
    res1 = provider.get_profile_for_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert res1 is not None
    assert res1.id == "strat_v1"

    # Save V2 with newer timestamp
    p2 = StrategyProfile(
        id="strat_v2",
        name="Defensive Active V2",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.ACTIVE,
        params={"rsi_oversold": 30},
        created_at=base_dt + timedelta(minutes=5),
        promoted_at=base_dt + timedelta(minutes=5),
    )
    repo.save(p2)

    # Invalidate specifically DEFENSIVE_MACRO
    provider.invalidate_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)

    res2 = provider.get_profile_for_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert res2 is not None
    assert res2.id == "strat_v2"
    assert res2.params["rsi_oversold"] == 30

    # Test clear_cache
    provider.clear_cache()
    assert len(provider._cache) == 0
    assert len(provider._cache_timestamps) == 0
