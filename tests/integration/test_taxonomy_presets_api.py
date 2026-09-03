import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.dashboard.api import router


@pytest.mark.integration
def test_list_taxonomy_presets_api():
    app = FastAPI()
    app.include_router(router, prefix="/api")
    with TestClient(app) as client:
        resp = client.get("/api/market/taxonomy-presets")
        assert resp.status_code == 200
        data = resp.json()
        assert isinstance(data, list)
        assert len(data) >= 4

        taxonomies = [item["taxonomy"] for item in data]
        assert "BIST_EQUITY" in taxonomies
        assert "TEFAS_VARIABLE" in taxonomies
        assert "DEFENSIVE_MACRO" in taxonomies
        assert "COMMODITY_METALS" in taxonomies

        for item in data:
            assert "taxonomy" in item
            assert "name" in item
            assert "description" in item
            assert "rsi_oversold" in item
            assert "dip_buy_atr_multiplier" in item
            assert "profit_take_atr_multiplier" in item
            assert "profit_take_ratio" in item
            assert "trailing_stop_atr_multiplier" in item
            assert "sma_short" in item
            assert "sma_long" in item
            assert "cooldown_days" in item
            assert "execution_model" in item
            assert "settlement_lag_days" in item
