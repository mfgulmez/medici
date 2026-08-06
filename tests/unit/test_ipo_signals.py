from decimal import Decimal
from datetime import date
import pytest
from unittest.mock import MagicMock

from src.core.models import MarketRegime, SignalType, TradeAction, AssetType, PricePoint
from src.signals.rules import StrategyRules, check_ipo_alert, CeilingBreakRule
from src.signals.models import SignalContext
from src.signals.engine import SignalEngine


def test_check_ipo_alert_bull_regime():
    rules = StrategyRules()
    ipos = [
        {
            "company": "Test A.S.",
            "asset_code": "TEST",
            "book_building_dates": "20-22 July 2026",
            "status": "ACTIVE",
        }
    ]
    signals = check_ipo_alert(ipos, market_regime=MarketRegime.BULL)
    assert len(signals) == 1
    sig = signals[0]
    assert sig.signal_type == SignalType.IPO_ALERT
    assert sig.asset_code == "TEST"
    assert sig.action == TradeAction.BUY
    assert sig.confidence == 90
    assert "BULL" in sig.message


def test_check_ipo_alert_neutral_regime():
    rules = StrategyRules()
    ipos = [
        {
            "company": "Test A.S.",
            "asset_code": "TEST",
            "book_building_dates": "20-22 July 2026",
            "status": "ACTIVE",
        }
    ]
    signals = check_ipo_alert(ipos, market_regime=MarketRegime.NEUTRAL)
    assert len(signals) == 1
    sig = signals[0]
    assert sig.confidence == 85
    assert "Neutral" in sig.message


def test_check_ipo_alert_bear_regime():
    rules = StrategyRules()
    ipos = [
        {
            "company": "Test A.S.",
            "asset_code": "TEST",
            "book_building_dates": "20-22 July 2026",
            "status": "ACTIVE",
        }
    ]
    signals = check_ipo_alert(ipos, market_regime=MarketRegime.BEAR)
    assert len(signals) == 1
    sig = signals[0]
    assert sig.confidence == 40
    assert "BEAR market regime detected" in sig.message


def test_check_ipo_alert_filters_non_active():
    rules = StrategyRules()
    ipos = [
        {"company": "Upcoming A.S.", "asset_code": "UPC", "status": "UPCOMING"},
        {"company": "Completed A.S.", "asset_code": "CMP", "status": "COMPLETED"},
    ]
    signals = check_ipo_alert(ipos, market_regime=MarketRegime.BULL)
    assert len(signals) == 0


def test_check_ceiling_break_locked():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TEST",
        asset_type=AssetType.IPO,
        current_price=Decimal("11.00"),  # +10% from 10.00
        cost_basis=Decimal("10.00"),
        price_history=[
            PricePoint(date=date(2026, 7, 20), price=Decimal("10.00")),
            PricePoint(date=date(2026, 7, 21), price=Decimal("11.00")),
        ],
        policy_rate=Decimal("0.50"),
        inflation_rate=0.32,
    )
    signal = CeilingBreakRule().evaluate(ctx)
    assert signal is None  # Ceiling intact (+10.0%)


def test_check_ceiling_break_broken():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TEST",
        asset_type=AssetType.IPO,
        current_price=Decimal("10.50"),  # Only +5% from 10.00 (< 9.5%)
        cost_basis=Decimal("10.00"),
        price_history=[
            PricePoint(date=date(2026, 7, 20), price=Decimal("10.00")),
            PricePoint(date=date(2026, 7, 21), price=Decimal("10.50")),
        ],
        policy_rate=Decimal("0.50"),
        inflation_rate=0.32,
    )
    signal = CeilingBreakRule().evaluate(ctx)
    assert signal is not None
    assert signal.signal_type == SignalType.CEILING_BREAK
    assert signal.action == TradeAction.SELL
    assert signal.confidence == 90
    assert "70%" in signal.message


def test_check_ceiling_break_insufficient_history():
    rules = StrategyRules()
    ctx = SignalContext(
        asset_code="TEST",
        asset_type=AssetType.IPO,
        current_price=Decimal("10.50"),
        cost_basis=Decimal("10.00"),
        price_history=[PricePoint(date=date(2026, 7, 20), price=Decimal("10.00"))],
        policy_rate=Decimal("0.50"),
        inflation_rate=0.32,
    )
    assert CeilingBreakRule().evaluate(ctx) is None


def test_signal_engine_evaluate_ipos():
    rules = StrategyRules()
    mock_storage = MagicMock()
    mock_storage.get_signals.return_value = []

    engine = SignalEngine(
        rules=rules.get_rules(), cooldown_days=rules.cooldown_days, storage=mock_storage
    )
    ipos = [
        {
            "company": "New IPO",
            "asset_code": "NIPO",
            "status": "ACTIVE",
            "book_building_dates": "July 2026",
        }
    ]

    signals = engine.evaluate_ipos(ipos, market_regime=MarketRegime.BULL)
    assert len(signals) == 1
    assert signals[0].asset_code == "NIPO"
    mock_storage.save_signal.assert_called_once()
