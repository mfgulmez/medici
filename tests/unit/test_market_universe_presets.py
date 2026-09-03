import pytest

from src.core.models import AssetTaxonomy, TaxonomyPresetProfile
from src.market.universes import MarketUniverseProvider


@pytest.mark.unit
def test_asset_taxonomy_enum():
    assert AssetTaxonomy.BIST_EQUITY == "BIST_EQUITY"
    assert AssetTaxonomy.TEFAS_VARIABLE == "TEFAS_VARIABLE"
    assert AssetTaxonomy.DEFENSIVE_MACRO == "DEFENSIVE_MACRO"
    assert AssetTaxonomy.TEFAS_MONEY_MARKET == "TEFAS_MONEY_MARKET"
    assert AssetTaxonomy.COMMODITY_METALS == "COMMODITY_METALS"


@pytest.mark.unit
def test_get_all_taxonomy_presets():
    presets = MarketUniverseProvider.get_taxonomy_presets()
    assert len(presets) >= 4
    taxonomies = [p.taxonomy for p in presets]
    assert AssetTaxonomy.BIST_EQUITY in taxonomies
    assert AssetTaxonomy.TEFAS_VARIABLE in taxonomies
    assert AssetTaxonomy.DEFENSIVE_MACRO in taxonomies
    assert AssetTaxonomy.COMMODITY_METALS in taxonomies

    for p in presets:
        assert isinstance(p, TaxonomyPresetProfile)
        assert p.name
        assert p.description
        assert 10 <= p.rsi_oversold <= 40
        assert 1.0 <= p.dip_buy_atr_multiplier <= 5.0
        assert 2.0 <= p.profit_take_atr_multiplier <= 8.0
        assert 0.1 <= p.profit_take_ratio <= 1.0
        assert 1.0 <= p.trailing_stop_atr_multiplier <= 5.0
        assert p.sma_short < p.sma_long
        assert p.cooldown_days >= 1
        assert p.settlement_lag_days >= 0


@pytest.mark.unit
def test_get_preset_by_taxonomy():
    bist_preset = MarketUniverseProvider.get_preset_by_taxonomy(
        AssetTaxonomy.BIST_EQUITY
    )
    assert bist_preset is not None
    assert bist_preset.taxonomy == AssetTaxonomy.BIST_EQUITY
    assert bist_preset.rsi_oversold == 20
    assert bist_preset.dip_buy_atr_multiplier == 2.42
    assert bist_preset.profit_take_atr_multiplier == 4.35
    assert bist_preset.profit_take_ratio == 0.80
    assert bist_preset.trailing_stop_atr_multiplier == 2.25
    assert bist_preset.sma_short == 90
    assert bist_preset.sma_long == 165
    assert bist_preset.cooldown_days == 3
    assert bist_preset.execution_model == "INTRADAY_BAR"

    var_preset = MarketUniverseProvider.get_preset_by_taxonomy(
        AssetTaxonomy.TEFAS_VARIABLE
    )
    assert var_preset is not None
    assert var_preset.taxonomy == AssetTaxonomy.TEFAS_VARIABLE
    assert var_preset.rsi_oversold == 19
    assert var_preset.dip_buy_atr_multiplier == 2.45
    assert var_preset.profit_take_atr_multiplier == 4.55
    assert var_preset.profit_take_ratio == 0.90
    assert var_preset.trailing_stop_atr_multiplier == 2.40
    assert var_preset.sma_short == 95
    assert var_preset.sma_long == 160
    assert var_preset.cooldown_days == 4
    assert var_preset.execution_model == "FORWARD_NAV_T1"

    defensive_preset = MarketUniverseProvider.get_preset_by_taxonomy(
        AssetTaxonomy.DEFENSIVE_MACRO
    )
    assert defensive_preset is not None
    assert defensive_preset.taxonomy == AssetTaxonomy.DEFENSIVE_MACRO
    assert defensive_preset.rsi_oversold == 22
    assert defensive_preset.dip_buy_atr_multiplier == 2.40
    assert defensive_preset.profit_take_atr_multiplier == 4.60
    assert defensive_preset.profit_take_ratio == 0.85
    assert defensive_preset.trailing_stop_atr_multiplier == 2.20
    assert defensive_preset.sma_short == 85
    assert defensive_preset.sma_long == 165
    assert defensive_preset.cooldown_days == 4
    assert defensive_preset.execution_model == "FORWARD_NAV_T1"

    metals_preset = MarketUniverseProvider.get_preset_by_taxonomy(
        AssetTaxonomy.COMMODITY_METALS
    )
    assert metals_preset is not None
    assert metals_preset.taxonomy == AssetTaxonomy.COMMODITY_METALS
    assert metals_preset.rsi_oversold == 21
    assert metals_preset.dip_buy_atr_multiplier == 2.42
    assert metals_preset.profit_take_atr_multiplier == 4.60
    assert metals_preset.profit_take_ratio == 0.85
    assert metals_preset.trailing_stop_atr_multiplier == 2.15
    assert metals_preset.sma_short == 90
    assert metals_preset.sma_long == 150
    assert metals_preset.cooldown_days == 4
