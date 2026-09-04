import uuid
from datetime import UTC, datetime

import pytest

from src.core.models import (
    AssetTaxonomy,
    Signal,
    SignalType,
    TradeAction,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def memory_db(tmp_path):
    db_file = str(tmp_path / "test_signal_retirement.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_taxonomy_scoped_signal_retirement_and_emergency_preservation(memory_db):
    adapter = memory_db

    # 1. Seed test signals
    sig_bist_rsi = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=80,
        message="RSI Oversold",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_v1",
    )
    sig_bist_sma = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.SMA_CROSSOVER,
        asset_code="GARAN",
        action=TradeAction.BUY,
        confidence=75,
        message="Golden Cross",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_v1",
    )
    sig_bist_stop = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.STOP_LOSS,
        asset_code="THYAO",
        action=TradeAction.SELL,
        confidence=95,
        message="Trailing Stop Loss Triggered",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_v1",
    )
    sig_bist_vol = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.HIGH_VOLATILITY,
        asset_code="EREGL",
        action=TradeAction.SELL,
        confidence=90,
        message="High Volatility Circuit Breaker",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist_v1",
    )
    sig_gold = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.RSI,
        asset_code="GLD",
        action=TradeAction.BUY,
        confidence=70,
        message="Gold RSI",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_gold_v1",
    )
    sig_tefas = Signal(
        id=str(uuid.uuid4()),
        signal_type=SignalType.DIP_BUY,
        asset_code="TI3",
        action=TradeAction.BUY,
        confidence=85,
        message="TEFAS Dip Buy",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_tefas_v1",
    )

    for s in [
        sig_bist_rsi,
        sig_bist_sma,
        sig_bist_stop,
        sig_bist_vol,
        sig_gold,
        sig_tefas,
    ]:
        adapter.save_signal(s)

    # Initial assertion: 6 active signals
    active_initial = adapter.get_signals(active_only=True)
    assert len(active_initial) == 6

    # 2. Retire active signals for BIST_EQUITY when activating strat_bist_v2
    retired_count = adapter.deactivate_active_signals_by_taxonomy(
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        exempt_profile_id="strat_bist_v2",
    )
    assert retired_count == 2  # sig_bist_rsi and sig_bist_sma

    # 3. Assert active signals after retirement
    active_after = {s.id: s for s in adapter.get_signals(active_only=True)}
    assert len(active_after) == 4

    # The 2 non-emergency BIST signals must be inactive
    assert sig_bist_rsi.id not in active_after
    assert sig_bist_sma.id not in active_after

    # The 2 emergency BIST signals MUST remain active!
    assert sig_bist_stop.id in active_after
    assert sig_bist_vol.id in active_after

    # Other taxonomies (COMMODITY_METALS, TEFAS_VARIABLE) MUST remain active!
    assert sig_gold.id in active_after
    assert sig_tefas.id in active_after
