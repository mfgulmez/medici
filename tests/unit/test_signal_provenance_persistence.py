from datetime import UTC, datetime

import pytest

from src.core.models import Signal, SignalType, TradeAction
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def test_adapter(tmp_path):
    db_file = str(tmp_path / "test_provenance.db")
    adapter = SQLiteAdapter(db_file)
    return adapter


@pytest.mark.unit
def test_signal_provenance_persistence_and_retrieval(test_adapter):
    adapter = test_adapter

    # 1. Create a Signal with explicit strategy_profile_id
    sig = Signal(
        id="sig_test_123",
        signal_type=SignalType.DIP_BUY,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=85,
        message="Confluence: [DIP_BUY] Dip Buy Triggered",
        created_at=datetime.now(UTC),
        is_active=True,
        strategy_profile_id="strat_bist30_v1",
    )

    adapter.save_signal(sig)

    # 2. Retrieve by get_signal
    loaded = adapter.get_signal("sig_test_123")
    assert loaded is not None
    assert loaded.id == "sig_test_123"
    assert loaded.strategy_profile_id == "strat_bist30_v1"

    # 3. Retrieve via get_signals()
    signals = adapter.get_signals(active_only=True)
    matched = [s for s in signals if s.id == "sig_test_123"]
    assert len(matched) == 1
    assert matched[0].strategy_profile_id == "strat_bist30_v1"


@pytest.mark.unit
def test_legacy_signal_null_provenance(test_adapter):
    adapter = test_adapter

    # Legacy signal without strategy_profile_id
    sig = Signal(
        id="sig_legacy_456",
        signal_type=SignalType.RSI,
        asset_code="TI3",
        action=TradeAction.SELL,
        confidence=70,
        message="RSI Overbought",
        created_at=datetime.now(UTC),
        is_active=True,
    )

    adapter.save_signal(sig)

    loaded = adapter.get_signal("sig_legacy_456")
    assert loaded is not None
    assert loaded.strategy_profile_id is None
