import pytest

from src.market.universes import MarketUniverseProvider


@pytest.mark.unit
def test_get_all_universes():
    universes = MarketUniverseProvider.get_all_universes()
    assert len(universes) >= 6
    ids = [u.id for u in universes]
    assert "bist_30" in ids
    assert "tefas_equity_leaders" in ids
    assert "tefas_variable" in ids
    assert "defensive_macro" in ids
    assert "tefas_money_market" in ids
    assert "precious_metals" in ids

    for u in universes:
        assert len(u.assets) == u.asset_count
        assert u.asset_count > 0
        assert u.name
        assert u.category in ("BIST_EQUITY", "TEFAS_FUND", "COMMODITY_FX", "MIXED")


@pytest.mark.unit
def test_get_universe_by_id():
    bist30 = MarketUniverseProvider.get_universe_by_id("bist_30")
    assert bist30 is not None
    assert bist30.id == "bist_30"
    assert "THYAO" in bist30.assets
    assert bist30.asset_count == len(bist30.assets)

    non_existent = MarketUniverseProvider.get_universe_by_id("invalid_universe_id")
    assert non_existent is None
