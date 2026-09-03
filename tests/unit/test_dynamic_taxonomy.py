from decimal import Decimal

import pytest

from src.core.models import AssetType
from src.core.taxonomy import TaxonomyRegistry


@pytest.mark.unit
def test_resolve_tefas_metadata_equity_fund():
    # An unlisted fund with "Hisse Senedi" in title
    tax = TaxonomyRegistry.resolve_tefas_metadata(
        "ST1",
        fund_title="Strateji Portföy Birinci Hisse Senedi Fonu (Hisse Senedi Yoğun Fon)",
        fund_type="HİSSE SENEDİ ŞEMSİYE FONU",
    )
    assert tax.asset_type == AssetType.EQUITY
    assert tax.stopaj_rate == Decimal("0.00")
    assert tax.valor_buy_days == 1
    assert tax.valor_sell_days == 2
    assert tax.industry_sector == "EQUITY"
    assert not tax.is_high_beta_variable


@pytest.mark.unit
def test_resolve_tefas_metadata_variable_fund():
    # An unlisted fund with "Değişken" in title
    tax = TaxonomyRegistry.resolve_tefas_metadata(
        "BUY",
        fund_title="Bulls Portföy Birinci Değişken Fon",
        fund_type="DEĞİŞKEN ŞEMSİYE FONU",
    )
    assert tax.asset_type == AssetType.TEFAS_FUND
    assert tax.stopaj_rate == Decimal("0.10")
    assert tax.is_high_beta_variable is True
    assert tax.industry_sector == "VARIABLE"


@pytest.mark.unit
def test_resolve_tefas_metadata_money_market_fund():
    tax = TaxonomyRegistry.resolve_tefas_metadata(
        "801",
        fund_title="İş Portföy Para Piyasası Fonu",
        fund_type="PARA PİYASASI ŞEMSİYE FONU",
    )
    assert tax.asset_type == AssetType.MONEY_MARKET
    assert tax.stopaj_rate == Decimal("0.10")
    assert tax.valor_buy_days == 0
    assert tax.valor_sell_days == 0


@pytest.mark.unit
def test_resolve_tefas_metadata_foreign_equity():
    tax = TaxonomyRegistry.resolve_tefas_metadata(
        "YAY",
        fund_title="Yapı Kredi Portföy Yabancı Teknoloji Sektörü Hisse Senedi Fonu",
        fund_type="FON SEPETİ ŞEMSİYE FONU",
    )
    assert tax.stopaj_rate == Decimal("0.10")
