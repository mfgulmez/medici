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
    assert res_detail.json()["fund_code"] == "TIE"
    assert res_detail.json()["price"] == "25.0"

    res_funds_endpoint = client.get("/api/market/funds/TIE")
    assert res_funds_endpoint.status_code == 200
    assert res_funds_endpoint.json()["fund_code"] == "TIE"
    assert res_funds_endpoint.json()["price"] == "25.0"

    res_fund_singular = client.get("/api/market/fund/TIE")
    assert res_fund_singular.status_code == 200
    assert res_fund_singular.json()["fund_code"] == "TIE"

    # Non-existent asset should return 404
    mocks["market"].get_fund_price.return_value = Decimal("0")
    mocks["market"].get_stock_price.return_value = Decimal("0")
    res_not_found = client.get("/api/market/funds/NONEXISTENT")
    assert res_not_found.status_code == 404

    res_hist = client.get("/api/market/historical?asset_code=TIE&date=2026-01-01")
    assert res_hist.status_code == 200
    data = res_hist.json()
    assert "data" in data
    assert isinstance(data["data"], list)

    # Invalid date format should return 400 Bad Request
    res_invalid_date = client.get(
        "/api/market/historical?asset_code=TIE&date=invalid-date"
    )
    assert res_invalid_date.status_code == 400
    assert "Geçersiz tarih formatı" in res_invalid_date.json()["detail"]


def test_market_all(full_api_client):
    client, mocks = full_api_client
    mocks["market"].get_full_market_data.return_value = {
        "funds": {"TIE": {"price": Decimal("15"), "name": "TIE", "kind": "Hisse"}}
    }
    res_mkt_all = client.get("/api/market/all")
    assert res_mkt_all.status_code == 200
