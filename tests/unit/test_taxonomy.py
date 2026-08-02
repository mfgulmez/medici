import pytest
from decimal import Decimal
from src.core.taxonomy import TaxonomyRegistry
from src.core.models import AssetType

def test_taxonomy_classify():
    assert TaxonomyRegistry.classify("TIV") == AssetType.MONEY_MARKET
    assert TaxonomyRegistry.classify("TTE") == AssetType.EQUITY
    assert TaxonomyRegistry.classify("GLD") == AssetType.GOLD
    assert TaxonomyRegistry.classify("UNKNOWN") == AssetType.EQUITY  # default fallback
    
def test_taxonomy_get():
    # Known target
    target = TaxonomyRegistry.get("TIV")
    assert target.asset_type == AssetType.MONEY_MARKET
    assert target.valor_buy_days == 0
    assert target.valor_sell_days == 0
    assert target.stopaj_rate == Decimal('0.10')
    
    # Unknown target gets default
    target2 = TaxonomyRegistry.get("RANDOM_FUND")
    assert target2.asset_type == AssetType.EQUITY
    assert target2.valor_buy_days == 1
    assert target2.valor_sell_days == 2
    assert target2.stopaj_rate == Decimal('0.0')
