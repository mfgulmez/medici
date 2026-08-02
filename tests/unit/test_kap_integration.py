import pytest
from unittest.mock import MagicMock
from datetime import datetime

from src.core.models import SignalType, TradeAction, KAPDisclosure
from src.signals.rules import StrategyRules, check_kap_alert
from src.signals.engine import SignalEngine


def test_check_kap_alert_bullish():
    rules = StrategyRules()
    disc = KAPDisclosure(
        disclosure_index=123,
        stock_code="METEN",
        company_name="Metgun Enerji",
        subject="Ozel Durum Aciklamasi (Genel)",
        summary="Yatirim Karari",
        publish_date=datetime.now(),
        disclosure_class="ODA",
        event_type="SIPARIS",
        sentiment="BULLISH",
        impact_score=0.85,
        summary_tr="Sirket yeni bir enerji santrali yatirimi karari almistir.",
        urgency="HIGH"
    )
    sig = check_kap_alert(disc)
    assert sig is not None
    assert sig.signal_type == SignalType.KAP_ALERT
    assert sig.asset_code == "METEN"
    assert sig.action == TradeAction.BUY
    assert sig.confidence == 85
    assert "Metgun Enerji" in sig.message
    assert "SIPARIS" in sig.message


def test_check_kap_alert_bearish():
    rules = StrategyRules()
    disc = KAPDisclosure(
        disclosure_index=124,
        stock_code="METEN",
        company_name="Metgun Enerji",
        subject="Hukuki Surec",
        summary="Dava Acilmasi",
        publish_date=datetime.now(),
        disclosure_class="ODA",
        event_type="DAVA",
        sentiment="BEARISH",
        impact_score=0.75,
        summary_tr="Sirkete yuksek tutarli bir vergi cezasi davasi acilmistir.",
        urgency="HIGH"
    )
    sig = check_kap_alert(disc)
    assert sig is not None
    assert sig.signal_type == SignalType.KAP_ALERT
    assert sig.asset_code == "METEN"
    assert sig.action == TradeAction.SELL
    assert sig.confidence == 75


def test_check_kap_alert_neutral():
    rules = StrategyRules()
    disc = KAPDisclosure(
        disclosure_index=125,
        stock_code="METEN",
        company_name="Metgun Enerji",
        subject="Yonetim Degisikligi",
        summary="Yonetici Atamasi",
        publish_date=datetime.now(),
        disclosure_class="ODA",
        event_type="YONETIM_DEGISIKLIGI",
        sentiment="NEUTRAL",
        impact_score=0.50,
        summary_tr="Yeni finans direktoru atanmistir.",
        urgency="LOW"
    )
    sig = check_kap_alert(disc)
    assert sig is None


def test_evaluate_kap_disclosures_new():
    storage = MagicMock()
    # Mock database check to return False (does not exist)
    storage.has_kap_disclosure.return_value = False
    
    engine = SignalEngine(rules=StrategyRules().get_rules(), cooldown_days=5, storage=storage)
    
    adapter = MagicMock()
    adapter.fetch_disclosure_body.return_value = "Sirket yeni bir ihale kazanmistir."
    
    analyzer = MagicMock()
    analyzer.analyze_disclosure.return_value = {
        "event_type": "SIPARIS",
        "sentiment": "BULLISH",
        "impact_score": 0.90,
        "summary_tr": "Sirket yeni bir ihale kazanmistir.",
        "urgency": "HIGH"
    }
    
    raw_disclosures = [
        {
            "disclosureIndex": 999,
            "stockCodes": "METEN",
            "kapTitle": "Metgun Enerji",
            "subject": "Ihale",
            "summary": "Ihale Kazanma",
            "publishDate": "22.07.2026 14:33:00",
            "disclosureClass": "ODA"
        }
    ]
    
    triggered = engine.evaluate_kap_disclosures(
        raw_disclosures=raw_disclosures,
        adapter=adapter,
        analyzer=analyzer,
        watched_tickers=["METEN"]
    )
    
    assert len(triggered) == 1
    sig = triggered[0]
    # After bug fix: evaluate_kap_disclosures now returns Signal objects (not KAPDisclosure)
    assert sig.asset_code == "METEN"
    assert sig.signal_type == SignalType.KAP_ALERT
    assert sig.action == TradeAction.BUY
    assert sig.confidence == 90  # impact_score 0.90 * 100
    
    # Verify saved to storage
    assert storage.save_kap_disclosure.call_count == 1
    assert storage.save_signal.call_count == 1
