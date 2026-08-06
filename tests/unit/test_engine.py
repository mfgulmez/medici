import pytest
from unittest.mock import MagicMock
from decimal import Decimal
from datetime import datetime

from src.core.models import AssetType, SignalType, TradeAction, Signal, MarketRegime
from src.signals.engine import SignalEngine
from src.signals.protocols import IRule
from src.signals.models import SignalContext
from src.signals.rules import DipBuyRule


def test_evaluate_signals():
    mock_rule = MagicMock(spec=IRule)
    mock_rule.__class__.__name__ = "MockRule"

    dip_sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_rule.evaluate.return_value = dip_sig

    mock_storage = MagicMock()
    mock_storage.get_signals.return_value = []
    mock_storage.get_latest_signal_date.return_value = None

    engine = SignalEngine(rules=[mock_rule], storage=mock_storage, cooldown_days=5)

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("12.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    new_signals = engine.evaluate([ctx])

    assert len(new_signals) == 1
    assert new_signals[0].signal_type == SignalType.DIP_BUY
    assert mock_storage.save_signal.call_count == 1
    assert "Confluence" in new_signals[0].message
    saved_sig = mock_storage.save_signal.call_args[0][0]
    assert saved_sig.signal_type == SignalType.DIP_BUY
    assert saved_sig.action == TradeAction.BUY
    assert "Confluence:" in saved_sig.message


def test_evaluate_deduplicates_active_signals():
    mock_rule = MagicMock(spec=IRule)

    dip_sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_rule.evaluate.return_value = dip_sig

    mock_storage = MagicMock()
    active_sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_storage.get_signals.return_value = [active_sig]
    mock_storage.get_latest_signal_date.return_value = None

    engine = SignalEngine(rules=[mock_rule], storage=mock_storage, cooldown_days=5)

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("12.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    new_signals = engine.evaluate([ctx])
    assert len(new_signals) == 0


def test_evaluate_deactivates_conflicting_signals():
    mock_rule = MagicMock(spec=IRule)

    dip_sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_rule.evaluate.return_value = dip_sig

    mock_storage = MagicMock()
    # Assume a SELL signal is active
    active_sell = Signal(
        id="sell_123",
        signal_type=SignalType.RSI,
        asset_code="TIE",
        action=TradeAction.SELL,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_storage.get_signals.return_value = [active_sell]
    mock_storage.get_latest_signal_date.return_value = None
    mock_storage.get_signal.return_value = active_sell

    engine = SignalEngine(rules=[mock_rule], storage=mock_storage, cooldown_days=5)

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("12.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    new_signals = engine.evaluate([ctx])

    assert len(new_signals) == 1
    mock_storage.save_signal.assert_any_call(active_sell)  # Called during deactivate
    assert active_sell.is_active is False


def test_cooldown_period():
    mock_rule = MagicMock(spec=IRule)

    dip_sig = Signal(
        signal_type=SignalType.DIP_BUY,
        asset_code="TIE",
        action=TradeAction.BUY,
        confidence=80,
        message="",
        created_at=datetime.now(),
    )
    mock_rule.evaluate.return_value = dip_sig

    mock_storage = MagicMock()
    mock_storage.get_signals.return_value = []
    mock_storage.get_latest_signal_date.return_value = None

    engine = SignalEngine(rules=[mock_rule], storage=mock_storage, cooldown_days=5)

    ctx = SignalContext(
        asset_code="TIE",
        asset_type=AssetType.EQUITY,
        current_price=Decimal("10.00"),
        cost_basis=Decimal("12.00"),
        price_history=[],
        policy_rate=Decimal("0.5"),
        inflation_rate=0.3,
    )

    # First eval -> generates signal
    sigs1 = engine.evaluate([ctx])
    assert len(sigs1) == 1

    # Second eval -> should be in cooldown
    mock_storage.get_latest_signal_date.return_value = datetime.now()
    sigs2 = engine.evaluate([ctx])
    assert len(sigs2) == 0


def test_market_regime():
    mock_storage = MagicMock()

    engine = SignalEngine(rules=[], storage=mock_storage, cooldown_days=5)

    # Neutral
    mock_storage.get_signals.return_value = []
    mock_storage.get_latest_signal_date.return_value = None
    assert engine.evaluate_market_regime() == MarketRegime.NEUTRAL

    # Volatility -> BEAR
    mock_storage.get_signals.return_value = [
        Signal(
            signal_type=SignalType.HIGH_VOLATILITY,
            asset_code="TIE",
            action=TradeAction.SELL,
            confidence=100,
            message="",
            created_at=datetime.now(),
        )
    ]
    assert engine.evaluate_market_regime() == MarketRegime.BEAR

    # Rate Cut -> BULL
    mock_storage.get_signals.return_value = [
        Signal(
            signal_type=SignalType.RATE_CUT,
            asset_code="USD",
            action=TradeAction.BUY,
            confidence=100,
            message="",
            created_at=datetime.now(),
        )
    ]
    assert engine.evaluate_market_regime() == MarketRegime.BULL

    # Death Cross -> BEAR
    mock_storage.get_signals.return_value = [
        Signal(
            signal_type=SignalType.SMA_CROSSOVER,
            asset_code="TIE",
            action=TradeAction.SELL,
            confidence=100,
            message="",
            created_at=datetime.now(),
        )
    ]
    assert engine.evaluate_market_regime() == MarketRegime.BEAR
