from datetime import UTC, date, datetime, timedelta
from decimal import Decimal

import pytest

from src.core.models import (
    AssetTaxonomy,
    AssetType,
    PricePoint,
    SignalType,
    StrategyProfile,
    StrategyProfileStatus,
    TradeAction,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.engine import SignalEngine
from src.signals.indicators import TechnicalIndicators
from src.signals.models import SignalContext
from src.signals.profile_provider import DatabaseStrategyProfileProvider
from src.signals.rules import StrategyRules


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_engine_live.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_signal_engine_dynamic_taxonomy_rule_evaluation(memory_db):
    adapter = memory_db
    repo = StrategyProfileRepository(adapter)

    # 1. Setup Active BIST profile with RSI oversold = 40 (Aggressive threshold)
    bist_profile = StrategyProfile(
        id="strat_bist_active_v1",
        name="BIST Active 40",
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        status=StrategyProfileStatus.ACTIVE,
        params={
            "rsi_oversold": 40,
            "dip_buy_atr_multiplier": 2.0,
            "profit_take_atr_multiplier": 4.0,
            "sma_short_period": 50,
            "sma_long_period": 150,
            "cooldown_days": 0,
        },
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(bist_profile)

    # 2. Setup Active TEFAS profile with RSI oversold = 15 (Strict threshold)
    tefas_profile = StrategyProfile(
        id="strat_tefas_active_v1",
        name="TEFAS Strict 15",
        taxonomy=AssetTaxonomy.TEFAS_VARIABLE,
        status=StrategyProfileStatus.ACTIVE,
        params={
            "rsi_oversold": 15,
            "dip_buy_atr_multiplier": 2.5,
            "profit_take_atr_multiplier": 4.5,
            "sma_short_period": 80,
            "sma_long_period": 160,
            "cooldown_days": 0,
        },
        created_at=datetime.now(UTC),
        promoted_at=datetime.now(UTC),
    )
    repo.save(tefas_profile)

    provider = DatabaseStrategyProfileProvider(repo)
    storage = adapter

    engine = SignalEngine(
        rules=StrategyRules(),
        storage=storage,
        profile_provider=provider,
        cooldown_days=0,
    )

    # 3. Build price history with RSI ~ 28
    base_date = date.today() - timedelta(days=25)
    raw_vals = [
        100.0,
        99.0,
        98.0,
        99.0,
        98.0,
        97.0,
        98.0,
        97.0,
        96.0,
        97.0,
        96.0,
        95.0,
        96.0,
        95.0,
        94.0,
        95.0,
        94.0,
        93.0,
        94.0,
        93.0,
        92.0,
        93.0,
        92.0,
        91.0,
        90.0,
    ]
    prices = [
        PricePoint(date=base_date + timedelta(days=i), price=Decimal(str(v)))
        for i, v in enumerate(raw_vals)
    ]
    calculated_rsi = TechnicalIndicators.rsi([p.price for p in prices], period=14)
    assert calculated_rsi is not None and 15 < calculated_rsi < 40

    ctx_bist = SignalContext(
        asset_code="THYAO",
        current_price=prices[-1].price,
        cost_basis=Decimal("0.0"),
        price_history=prices,
        policy_rate=0.45,
        inflation_rate=0.32,
        asset_type=AssetType.EQUITY,
    )

    ctx_tefas = SignalContext(
        asset_code="TI3",
        current_price=prices[-1].price,
        cost_basis=Decimal("0.0"),
        price_history=prices,
        policy_rate=0.45,
        inflation_rate=0.32,
        asset_type=AssetType.TEFAS_FUND,
    )

    # Evaluate both contexts
    signals = engine.evaluate([ctx_bist, ctx_tefas])

    # BIST (THYAO) with oversold=40 should generate RSI BUY signal with strat_bist_active_v1 provenance
    bist_rsi_sigs = [
        s
        for s in signals
        if s.asset_code == "THYAO"
        and s.signal_type == SignalType.RSI
        and s.action == TradeAction.BUY
    ]
    assert len(bist_rsi_sigs) == 1
    assert bist_rsi_sigs[0].strategy_profile_id == "strat_bist_active_v1"

    # TEFAS (TI3) with oversold=15 should NOT trigger RSI BUY because RSI is ~28 > 15
    tefas_rsi_sigs = [
        s for s in signals if s.asset_code == "TI3" and s.signal_type == SignalType.RSI
    ]
    assert len(tefas_rsi_sigs) == 0


@pytest.mark.unit
def test_emergency_rules_priority_and_suppression(memory_db):
    adapter = memory_db
    repo = StrategyProfileRepository(adapter)
    provider = DatabaseStrategyProfileProvider(repo)
    storage = adapter

    engine = SignalEngine(
        rules=StrategyRules(),
        storage=storage,
        profile_provider=provider,
        cooldown_days=0,
    )

    # Build volatile price series (>25% annualized volatility)
    base_date = date.today() - timedelta(days=30)
    raw_vals = [
        100.0,
        110.0,
        95.0,
        112.0,
        92.0,
        115.0,
        88.0,
        118.0,
        85.0,
        120.0,
        80.0,
        122.0,
        78.0,
        125.0,
        75.0,
        128.0,
        72.0,
        130.0,
        70.0,
        135.0,
        65.0,
    ]
    prices = [
        PricePoint(date=base_date + timedelta(days=i), price=Decimal(str(v)))
        for i, v in enumerate(raw_vals)
    ]

    ctx_bist = SignalContext(
        asset_code="THYAO",
        current_price=prices[-1].price,
        cost_basis=Decimal("0.0"),
        price_history=prices,
        policy_rate=0.45,
        inflation_rate=0.32,
        asset_type=AssetType.EQUITY,
    )

    signals = engine.evaluate([ctx_bist])

    # Should generate emergency HIGH_VOLATILITY SELL signal, suppressing any BUY signals
    vol_sigs = [s for s in signals if s.signal_type == SignalType.HIGH_VOLATILITY]
    assert len(vol_sigs) == 1
    assert vol_sigs[0].action == TradeAction.SELL

    buy_sigs = [s for s in signals if s.action == TradeAction.BUY]
    assert len(buy_sigs) == 0
