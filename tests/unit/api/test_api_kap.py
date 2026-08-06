import pytest
from datetime import datetime, timezone
from decimal import Decimal
from src.core.models import AssetType, KAPDisclosure


def test_kap_check_endpoint(full_api_client):
    client, mocks = full_api_client

    from src.portfolio.models import HoldingSummary

    mocks["valuator"].get_portfolio_summary.return_value.holdings = [
        HoldingSummary(
            asset_code="THYAO",
            asset_type=AssetType.EQUITY,
            quantity=Decimal("100"),
            cost_basis=Decimal("200"),
            current_price=Decimal("250"),
            current_value=Decimal("25000"),
            pnl=Decimal("5000"),
            pnl_pct=25.0,
            weight=1.0,
        )
    ]

    mocks["market"].get_active_ipos.return_value = [
        {"asset_code": "IPO1", "status": "ACTIVE"}
    ]
    mocks["kap_adapter"].fetch_recent_disclosures.return_value = [
        {"index": 1, "stock_code": "THYAO"}
    ]

    disc = KAPDisclosure(
        id="k1",
        disclosure_index=1,
        stock_code="THYAO",
        company_name="THY",
        subject="Subj",
        summary="Sum",
        publish_date=datetime.now(timezone.utc),
        disclosure_class="Ozel",
        event_type="Ozel",
        sentiment="BULLISH",
        impact_score=0.8,
        summary_tr="Sum TR",
        urgency="HIGH",
        is_processed=False,
    )
    mocks["signal_engine"].evaluate_kap_disclosures.return_value = [disc]

    res = client.post("/api/kap/check")
    assert res.status_code == 200
    assert res.json()["status"] == "success"
    assert res.json()["new_signals"] == 1
    mocks["notif"].send_kap_alert.assert_called_once_with(disc)
