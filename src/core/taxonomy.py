from dataclasses import dataclass
from datetime import time
from decimal import Decimal

from src.core.models import AssetType

CURRENCY_CODES = {
    "USD",
    "EUR",
    "GBP",
    "CHF",
    "JPY",
    "CAD",
    "AUD",
    "DKK",
    "SEK",
    "NOK",
    "KWD",
    "SAR",
    "AED",
    "RUB",
    "BGN",
    "RON",
    "CNY",
    "PLN",
    "SGD",
    "BRL",
    "INR",
    "KRW",
    "MXN",
    "MYR",
    "NZD",
    "PHP",
    "THB",
    "TWD",
    "ZAR",
    "QAR",
    "IRR",
    "PKR",
    "AZN",
    "EGP",
    "CZK",
    "HKD",
    "HUF",
    "IDR",
    "ILS",
    "TRY",
    "TL",
    "CLP",
    "COP",
    "PEN",
    "UAH",
    "VND",
    "DOP",
    "RSD",
    "CASH",
}

GOLD_CODES = {
    "GOLD",
    "GLD",
    "ALTIN",
    "XAU",
    "XAU/TRY",
    "GA1",
    "GRAM_GOLD",
    "ALT",
    "ALTIN_S1",
    "ALTINS1",
}


@dataclass
class AssetTaxonomy:
    asset_type: AssetType
    valor_buy_days: int
    valor_sell_days: int
    stopaj_rate: Decimal
    market_proxy: str | None = None
    tefas_cutoff_time: time | None = None
    industry_sector: str = "GENERAL"


class TaxonomyRegistry:
    _registry: dict[AssetType, AssetTaxonomy] = {
        AssetType.TEFAS_FUND: AssetTaxonomy(
            AssetType.TEFAS_FUND,
            1,
            2,
            Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="FUNDS",
        ),
        AssetType.BES_FUND: AssetTaxonomy(
            AssetType.BES_FUND,
            1,
            2,
            Decimal("0.00"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="PENSION",
        ),
        AssetType.MONEY_MARKET: AssetTaxonomy(
            AssetType.MONEY_MARKET,
            0,
            0,
            Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="DEFENSIVE",
        ),
        AssetType.FIXED_INCOME: AssetTaxonomy(
            AssetType.FIXED_INCOME,
            1,
            1,
            Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="DEFENSIVE",
        ),
        AssetType.FOREIGN_EQUITY: AssetTaxonomy(
            AssetType.FOREIGN_EQUITY,
            1,
            3,
            Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="FOREIGN_EQUITY",
        ),
        AssetType.EQUITY: AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            industry_sector="EQUITY",
        ),
        AssetType.IPO: AssetTaxonomy(
            AssetType.IPO,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            industry_sector="IPO",
        ),
        AssetType.GOLD: AssetTaxonomy(
            AssetType.GOLD, 0, 0, Decimal("0.002"), industry_sector="DEFENSIVE"
        ),
        AssetType.CURRENCY: AssetTaxonomy(
            AssetType.CURRENCY, 0, 0, Decimal("0.002"), industry_sector="DEFENSIVE"
        ),
        AssetType.DEPOSIT: AssetTaxonomy(
            AssetType.DEPOSIT, 0, 0, Decimal("0.00"), industry_sector="DEFENSIVE"
        ),
        AssetType.CASH: AssetTaxonomy(
            AssetType.CASH, 0, 0, Decimal("0.00"), industry_sector="DEFENSIVE"
        ),
    }

    # Specific asset code overrides (e.g. tax exemptions for specific funds)
    _asset_overrides: dict[str, AssetTaxonomy] = {
        # Turkish Stock-Intensive TEFAS Funds (Hisse Senedi Yoğun Fonlar - 0% Stopaj per Geçici 67. Madde)
        "TIE": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="EQUITY",
        ),
        "TTE": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="TECHNOLOGY",
        ),
        "AYA": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="EQUITY",
        ),
        "YAS": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="EQUITY",
        ),
        "HKH": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="EQUITY",
        ),
        "MAC": AssetTaxonomy(
            AssetType.EQUITY,
            1,
            2,
            Decimal("0.00"),
            market_proxy="XU100",
            tefas_cutoff_time=time(13, 30),
            industry_sector="EQUITY",
        ),
    }

    @classmethod
    def get_taxonomy(cls, asset_type: AssetType, asset_code: str = "") -> AssetTaxonomy:
        if asset_code in cls._asset_overrides:
            return cls._asset_overrides[asset_code]
        return cls._registry.get(
            asset_type, AssetTaxonomy(asset_type, 1, 2, Decimal("0.10"))
        )

    @classmethod
    def classify(cls, code: str) -> AssetType:
        code = code.upper().strip()
        base_code = code.split("/")[0]
        if code in GOLD_CODES or base_code in GOLD_CODES:
            return AssetType.GOLD
        if (
            code in CURRENCY_CODES
            or base_code in CURRENCY_CODES
            or code.endswith("/TRY")
        ):
            return AssetType.CURRENCY
        if code in ("TRY", "TL", "CASH"):
            return AssetType.CASH
        if len(code) == 3:
            return cls.get_fund_asset_type(code)
        return AssetType.EQUITY

    @classmethod
    def get(cls, asset_code: str) -> AssetTaxonomy:
        asset_type = cls.classify(asset_code)
        return cls.get_taxonomy(asset_type, asset_code)

    @classmethod
    def get_fund_asset_type(cls, code: str) -> AssetType:
        """Classify a fund code to its AssetType based on known prefix/suffix patterns."""
        code = code.upper().strip()
        if code in ("TIE", "TTE", "AYA", "YAS", "HKH", "MAC"):
            return AssetType.EQUITY
        elif code in ("TIV", "IPB", "PPF", "TI1", "801", "802", "803"):
            return AssetType.MONEY_MARKET
        elif code in ("AFA", "YAY"):
            return AssetType.FOREIGN_EQUITY
        elif code in ("IPV",):
            return AssetType.FIXED_INCOME
        elif code in ("IPO", "IPO_FUND") or code.startswith("IPO_"):
            return AssetType.IPO
        elif code in GOLD_CODES:
            return AssetType.GOLD
        return AssetType.TEFAS_FUND
