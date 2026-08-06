import pytest
from decimal import Decimal


def test_fund_detail_and_historical(full_api_client):
    client, mocks = full_api_client
    mocks["market"].get_full_market_data.return_value = {
        "funds": {"TIE": {"price": 25.0, "name": "TIE Fund"}}
    }
    mocks["market"].get_fund_price.return_value = 25.0
    mocks["storage"].get_price_history.return_value = []

    res_detail = client.get("/api/market/fund_detail?code=TIE")
    assert res_detail.status_code == 200

    res_hist = client.get("/api/market/historical?asset_code=TIE&date=2026-01-01")
    assert res_hist.status_code == 200


def test_market_all(full_api_client):
    client, mocks = full_api_client
    mocks["market"].get_full_market_data.return_value = {
        "funds": {"TIE": {"price": Decimal("15"), "name": "TIE", "kind": "Hisse"}}
    }
    res_mkt_all = client.get("/api/market/all")
    assert res_mkt_all.status_code == 200
