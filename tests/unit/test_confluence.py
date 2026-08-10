from datetime import UTC, datetime
from decimal import Decimal
from unittest.mock import Mock

import pytest

from src.core.models import Signal, SignalType, TradeAction
from src.signals.engine import SignalEngine
from src.signals.models import SignalContext


@pytest.fixture
def mock_storage():
    storage = Mock()
    storage.get_signals.return_value = []
    storage.get_latest_signal_date.return_value = None
    return storage


def test_confluence_buy_signals(mock_storage):
    # Two rules returning BUY
    rule1 = Mock()
    rule1.evaluate.return_value = Signal(
        SignalType.RSI, "AAPL", TradeAction.BUY, 60, "RSI", datetime.now(UTC)
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.MACD_CROSSOVER,
        "AAPL",
        TradeAction.BUY,
        70,
        "MACD",
        datetime.now(UTC),
    )

    engine = SignalEngine([rule1, rule2], mock_storage, cooldown_days=0)
    ctx = SignalContext(
        asset_code="AAPL",
        current_price=Decimal("150"),
        price_history=[],
        asset_type=None,
    )

    signals = engine.evaluate([ctx])

    assert len(signals) == 1
    sig = signals[0]
    assert sig.action == TradeAction.BUY
    # Base confidence: MACD_CROSSOVER (70) + boost from RSI (weight 1.0 * 5) = 75
    assert sig.confidence == 75
    assert "Confluence: " in sig.message
    assert "[RSI]" in sig.message
    assert "[MACD_CROSSOVER]" in sig.message
    assert sig.signal_type in (SignalType.MACD_CROSSOVER, SignalType.RSI)


def test_confluence_sell_signals(mock_storage):
    rule1 = Mock()
    rule1.evaluate.return_value = Signal(
        SignalType.RSI, "AAPL", TradeAction.SELL, 80, "RSI", datetime.now(UTC)
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.PROFIT_TAKE,
        "AAPL",
        TradeAction.SELL,
        50,
        "Profit",
        datetime.now(UTC),
    )

    engine = SignalEngine([rule1, rule2], mock_storage, cooldown_days=0)
    ctx = SignalContext(
        asset_code="AAPL",
        current_price=Decimal("150"),
        price_history=[],
        asset_type=None,
    )

    signals = engine.evaluate([ctx])

    assert len(signals) == 1
    sig = signals[0]
    assert sig.action == TradeAction.SELL
    # Base confidence: RSI (80) + boost from PROFIT_TAKE (weight 1.5 * 5) = 87
    assert sig.confidence == 87
    assert sig.signal_type == SignalType.RSI  # since it had highest confidence in group


def test_high_volatility_priority(mock_storage):
    rule1 = Mock()
    rule1.evaluate.return_value = Signal(
        SignalType.HIGH_VOLATILITY,
        "AAPL",
        TradeAction.SELL,
        90,
        "Vol",
        datetime.now(UTC),
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.RSI, "AAPL", TradeAction.SELL, 95, "RSI", datetime.now(UTC)
    )

    engine = SignalEngine([rule1, rule2], mock_storage, cooldown_days=0)
    ctx = SignalContext(
        asset_code="AAPL",
        current_price=Decimal("150"),
        price_history=[],
        asset_type=None,
    )

    signals = engine.evaluate([ctx])

    assert len(signals) == 1
    sig = signals[0]
    assert sig.action == TradeAction.SELL
    # HIGH_VOLATILITY has priority in sorting, so it becomes the signal_type
    assert sig.signal_type == SignalType.HIGH_VOLATILITY


def test_confidence_cap(mock_storage):
    rule1 = Mock()
    # Mocking extremely high confidences to ensure cap at 100
    rule1.evaluate.return_value = Signal(
        SignalType.HIGH_VOLATILITY,
        "AAPL",
        TradeAction.SELL,
        200,
        "Vol",
        datetime.now(UTC),
    )

    engine = SignalEngine([rule1], mock_storage, cooldown_days=0)
    ctx = SignalContext(
        asset_code="AAPL",
        current_price=Decimal("150"),
        price_history=[],
        asset_type=None,
    )

    signals = engine.evaluate([ctx])

    assert len(signals) == 1
    assert signals[0].confidence == 100
