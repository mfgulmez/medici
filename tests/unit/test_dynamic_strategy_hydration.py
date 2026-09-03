from datetime import UTC, datetime
from unittest.mock import MagicMock

import pytest

from src.core.models import (
    AssetTaxonomy,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.engine import SignalEngine
from src.signals.profile_provider import DatabaseStrategyProfileProvider
from src.signals.rules import StrategyRules


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_hydration.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_dynamic_strategy_hydration_per_taxonomy(memory_db):
    adapter = memory_db
    repo = StrategyProfileRepository(adapter)

    # 1. Save an active profile for DEFENSIVE_MACRO with dip_buy_atr_multiplier=2.40
    defensive_profile = StrategyProfile(
        id="strat_def_active",
        name="Defensive Macro Active",
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        status=StrategyProfileStatus.ACTIVE,
        params={
            "rsi_oversold": 22,
            "dip_buy_atr_multiplier": 2.40,
            "profit_take_atr_multiplier": 4.60,
            "sma_short_period": 85,
            "sma_long_period": 165,
            "cooldown_days": 4,
        },
        created_at=datetime.now(UTC),
    )
    repo.save(defensive_profile)

    provider = DatabaseStrategyProfileProvider(repo)
    fetched_def = provider.get_profile_for_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert fetched_def is not None
    assert fetched_def.params["dip_buy_atr_multiplier"] == 2.40

    # 2. For TEFAS_VARIABLE (no profile in DB yet), verify it falls back to STANDARD_TAXONOMY_PRESETS
    fallback_tefas = provider.get_profile_for_taxonomy(AssetTaxonomy.TEFAS_VARIABLE)
    assert fallback_tefas is not None
    assert fallback_tefas.params["rsi_oversold"] == 19

    # 3. Create SignalEngine with provider and verify dynamic rule hydration
    rules = StrategyRules()
    storage = MagicMock()
    engine = SignalEngine(rules=rules, storage=storage, profile_provider=provider)

    hydrated_rules = engine.get_rules_for_taxonomy(AssetTaxonomy.DEFENSIVE_MACRO)
    assert hydrated_rules.rsi_oversold == 22
    assert hydrated_rules.dip_buy_atr_multiplier == 2.40
    assert hydrated_rules.sma_short == 85
