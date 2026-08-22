import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router


@pytest.mark.integration
def test_list_market_universes_api():
    app = FastAPI()
    app.include_router(router, prefix="/api")
    with TestClient(app) as client:
        resp = client.get("/api/market/universes")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 6

        ids = [item["id"] for item in data]
        assert "bist_30" in ids
        assert "tefas_equity_leaders" in ids

        for item in data:
            assert "id" in item
            assert "name" in item
            assert "category" in item
            assert "asset_count" in item
            assert "assets" in item
            assert len(item["assets"]) == item["asset_count"]
