import pytest
from unittest.mock import Mock, patch
from decimal import Decimal
from datetime import datetime, timezone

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
        SignalType.RSI, "AAPL", TradeAction.BUY, 60, "RSI", datetime.now(timezone.utc)
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.MACD_CROSSOVER,
        "AAPL",
        TradeAction.BUY,
        70,
        "MACD",
        datetime.now(timezone.utc),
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
    # Weights for RSI(1.0) and MACD(1.0). Average confidence: (60*1 + 70*1)/2 = 65
    assert sig.confidence == 65
    assert "Confluence: " in sig.message
    assert "[RSI]" in sig.message
    assert "[MACD_CROSSOVER]" in sig.message
    assert sig.signal_type in (SignalType.MACD_CROSSOVER, SignalType.RSI)


def test_confluence_sell_signals(mock_storage):
    rule1 = Mock()
    rule1.evaluate.return_value = Signal(
        SignalType.RSI, "AAPL", TradeAction.SELL, 80, "RSI", datetime.now(timezone.utc)
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.PROFIT_TAKE,
        "AAPL",
        TradeAction.SELL,
        50,
        "Profit",
        datetime.now(timezone.utc),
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
    # Weights: RSI(1.0), PROFIT_TAKE(1.5). (80*1.0 + 50*1.5) / 2.5 = (80 + 75) / 2.5 = 155 / 2.5 = 62
    assert sig.confidence == 62
    assert sig.signal_type == SignalType.RSI  # since it had highest confidence in group


def test_high_volatility_priority(mock_storage):
    rule1 = Mock()
    rule1.evaluate.return_value = Signal(
        SignalType.HIGH_VOLATILITY,
        "AAPL",
        TradeAction.SELL,
        90,
        "Vol",
        datetime.now(timezone.utc),
    )
    rule2 = Mock()
    rule2.evaluate.return_value = Signal(
        SignalType.RSI, "AAPL", TradeAction.SELL, 95, "RSI", datetime.now(timezone.utc)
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
        datetime.now(timezone.utc),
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
