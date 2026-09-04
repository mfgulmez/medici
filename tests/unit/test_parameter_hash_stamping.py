from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import MagicMock

from src.core.models import (
    AssetType,
    PricePoint,
    Signal,
    SignalType,
    TradeAction,
)
from src.signals.engine import SignalEngine
from src.signals.models import SignalContext


def test_parameter_hash_canonical_ordering_invariance():
    """Verify that dictionaries with identical keys in different insertion orders yield identical hashes."""
    dict1 = {"rsi_oversold": 30, "sma_short": 20, "dip_buy_atr_multiplier": 1.5}
    dict2 = {"sma_short": 20, "dip_buy_atr_multiplier": 1.5, "rsi_oversold": 30}

    hash1 = SignalEngine.compute_parameter_hash(dict1)
    hash2 = SignalEngine.compute_parameter_hash(dict2)

    assert hash1 == hash2
    assert len(hash1) == 64  # SHA-256 hex string


def test_parameter_hash_mutation_detection():
    """Verify that altering any single parameter value changes the resulting SHA-256 hash."""
    base_params = {"rsi_oversold": 30, "sma_short": 20, "dip_buy_atr_multiplier": 1.5}
    mutated_params = {
        "rsi_oversold": 28,
        "sma_short": 20,
        "dip_buy_atr_multiplier": 1.5,
    }

    hash1 = SignalEngine.compute_parameter_hash(base_params)
    hash2 = SignalEngine.compute_parameter_hash(mutated_params)

    assert hash1 != hash2


def test_signal_generation_attaches_parameter_hash_and_trigger_metrics():
    """Verify that generated signals have non-empty parameter_hash and trigger_metrics."""

    class MockRule:
        def evaluate(self, ctx):
            return Signal(
                signal_type=SignalType.DIP_BUY,
                asset_code=ctx.asset_code,
                action=TradeAction.BUY,
                confidence=80,
                message="Dip buy triggered",
                created_at=datetime.now(UTC),
            )

    storage = MagicMock()
    storage.get_signals.return_value = []
    storage.get_latest_signal_date.return_value = None
    engine = SignalEngine(rules=[MockRule()], storage=storage)

    prices = [
        PricePoint(
            date=datetime(2026, 4, 1, tzinfo=UTC).date(), price=Decimal("100.0")
        ),
        PricePoint(date=datetime(2026, 4, 2, tzinfo=UTC).date(), price=Decimal("90.0")),
    ]
    ctx = SignalContext(
        asset_code="THYAO",
        current_price=Decimal("90.0"),
        price_history=prices,
        asset_type=AssetType.EQUITY,
    )

    signals = engine.evaluate([ctx])
    assert len(signals) > 0
    sig = signals[0]
    assert isinstance(sig.parameter_hash, str)
    assert isinstance(sig.trigger_metrics, dict)
    assert "close_price" in sig.trigger_metrics
    assert sig.trigger_metrics["close_price"] == 90.0


def test_sqlite_adapter_persists_parameter_hash_and_trigger_metrics(tmp_path):
    """Verify SQLite persistence and retrieval of parameter_hash and trigger_metrics."""
    from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

    db_path = str(tmp_path / "test_signals_hash.db")
    adapter = SQLiteAdapter(db_path)

    sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="THYAO",
        action=TradeAction.BUY,
        confidence=85,
        message="Dip buy triggered",
        created_at=datetime.now(UTC),
        parameter_hash="a" * 64,
        strategy_profile_id="strat-123",
        trigger_metrics={"rsi": 27.5, "atr_ratio": 1.4, "close_price": 95.0},
    )

    adapter.save_signal(sig)
    loaded_signals = adapter.get_signals(active_only=True)

    assert len(loaded_signals) == 1
    loaded = loaded_signals[0]
    assert loaded.id == sig.id
    assert loaded.parameter_hash == "a" * 64
    assert loaded.strategy_profile_id == "strat-123"
    assert loaded.trigger_metrics.get("rsi") == 27.5
    assert loaded.trigger_metrics.get("atr_ratio") == 1.4
    assert loaded.trigger_metrics.get("close_price") == 95.0
