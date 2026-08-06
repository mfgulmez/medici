import pytest
from unittest.mock import MagicMock, patch
from decimal import Decimal
from datetime import datetime, timezone
import json

from src.signals.kap_analyzer import KAPAnalyzer
from src.notifications.service import NotificationService
from src.core.models import KAPDisclosure


def test_kap_full_pipeline(db_adapter):
    """
    Integration test for KAP disclosure pipeline:
    1. Simulate fetching raw disclosure from KAP.
    2. Analyze disclosure using KAPAnalyzer (mocking external Gemini API call).
    3. Save analyzed disclosure into SQLite storage.
    4. Retrieve from SQLite storage and trigger NotificationService.
    """
    # Step 1: Raw disclosure simulation
    raw_disclosure = {
        "index": 999888,
        "stock_code": "THYAO",
        "company_name": "TÜRK HAVA YOLLARI A.Ş.",
        "subject": "Yeni Uçak Siparişi Hakkında",
        "summary": "Şirketimiz 10 adet yeni uçak alım kararı vermiştir.",
        "publish_date": datetime.now(timezone.utc),
        "disclosure_class": "Özel Durum Açıklaması (Genel)",
        "event_type": "Yatırım Kararı",
    }

    # Step 2: Analyze with KAPAnalyzer
    analyzer = KAPAnalyzer(api_key="test-key")
    mock_gemini_resp = {
        "candidates": [
            {
                "content": {
                    "parts": [
                        {
                            "text": json.dumps(
                                {
                                    "event_type": "BÜYÜME / YATIRIM",
                                    "sentiment": "BULLISH",
                                    "impact_score": 0.90,
                                    "summary_tr": "Şirket filo genişletmek amacıyla 10 yeni uçak siparişi vermiştir.",
                                    "urgency": "HIGH",
                                }
                            )
                        }
                    ]
                }
            }
        ]
    }

    with patch("httpx.Client.post") as mock_post:
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = mock_gemini_resp
        mock_post.return_value = mock_response

        analysis = analyzer.analyze_disclosure(
            raw_disclosure["company_name"],
            raw_disclosure["stock_code"],
            raw_disclosure["subject"],
            raw_disclosure["summary"],
            "Full details of aircraft order...",
        )

    assert analysis is not None
    assert analysis["sentiment"] == "BULLISH"
    assert analysis["impact_score"] == 0.90

    # Step 3: Create KAPDisclosure model and save to SQLite
    disc = KAPDisclosure(
        id="kap-int-1",
        disclosure_index=raw_disclosure["index"],
        stock_code=raw_disclosure["stock_code"],
        company_name=raw_disclosure["company_name"],
        subject=raw_disclosure["subject"],
        summary=raw_disclosure["summary"],
        publish_date=raw_disclosure["publish_date"],
        disclosure_class=raw_disclosure["disclosure_class"],
        event_type=analysis["event_type"],
        sentiment=analysis["sentiment"],
        impact_score=analysis["impact_score"],
        summary_tr=analysis["summary_tr"],
        urgency=analysis["urgency"],
        is_processed=False,
    )

    db_adapter.save_kap_disclosure(disc)

    # Verify retrieval from DB
    retrieved_list = [
        d for d in db_adapter.get_kap_disclosures(limit=50) if d.stock_code == "THYAO"
    ]
    assert len(retrieved_list) == 1
    retrieved = retrieved_list[0]
    assert retrieved.stock_code == "THYAO"
    assert retrieved.sentiment == "BULLISH"
    assert retrieved.impact_score == 0.90

    # Step 4: Send notification via NotificationService
    mock_email_port = MagicMock()
    notif_service = NotificationService(notifier=mock_email_port)
    notif_service.send_kap_alert(retrieved)

    mock_email_port.send_report.assert_called_once()
    subject, html_body = mock_email_port.send_report.call_args[0]
    assert "THYAO" in subject
    assert "🟢" in subject
    assert "10 yeni uçak siparişi" in html_body
