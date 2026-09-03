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
    is_high_beta_variable: bool = False


class TaxonomyRegistry:
    _registry: dict[AssetType, AssetTaxonomy] = {
        AssetType.TEFAS_FUND: AssetTaxonomy(
            AssetType.TEFAS_FUND,
            1,
            2,
            Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="FUNDS",
            is_high_beta_variable=False,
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

    _dynamic_cache: dict[str, AssetTaxonomy] = {}

    _TEFAS_CATEGORY_PATTERNS = [
        (
            "YABANCI",
            (AssetType.FOREIGN_EQUITY, 1, 3, Decimal("0.10"), "FOREIGN_EQUITY", False),
        ),
        (
            "EUROBOND",
            (AssetType.FIXED_INCOME, 1, 3, Decimal("0.10"), "FOREIGN_FIXED", False),
        ),
        ("FON SEPETİ", (AssetType.TEFAS_FUND, 1, 3, Decimal("0.10"), "FUNDS", False)),
        ("FON SEPETI", (AssetType.TEFAS_FUND, 1, 3, Decimal("0.10"), "FUNDS", False)),
        ("DEĞİŞKEN", (AssetType.TEFAS_FUND, 1, 2, Decimal("0.10"), "VARIABLE", True)),
        ("DEGISKEN", (AssetType.TEFAS_FUND, 1, 2, Decimal("0.10"), "VARIABLE", True)),
        ("SERBEST", (AssetType.TEFAS_FUND, 1, 2, Decimal("0.10"), "VARIABLE", True)),
        (
            "PARA PİYASASI",
            (AssetType.MONEY_MARKET, 0, 0, Decimal("0.10"), "DEFENSIVE", False),
        ),
        (
            "PARA PIYASASI",
            (AssetType.MONEY_MARKET, 0, 0, Decimal("0.10"), "DEFENSIVE", False),
        ),
        (
            "KIYMETLİ MADENLER",
            (AssetType.GOLD, 1, 1, Decimal("0.10"), "COMMODITY", False),
        ),
        (
            "KIYMETLI MADENLER",
            (AssetType.GOLD, 1, 1, Decimal("0.10"), "COMMODITY", False),
        ),
        (
            "BORÇLANMA",
            (AssetType.FIXED_INCOME, 1, 1, Decimal("0.10"), "FIXED_INCOME", False),
        ),
        (
            "BORCLANMA",
            (AssetType.FIXED_INCOME, 1, 1, Decimal("0.10"), "FIXED_INCOME", False),
        ),
        ("KATILIM", (AssetType.TEFAS_FUND, 1, 2, Decimal("0.00"), "ISLAMIC", False)),
        ("HİSSE SENEDİ", (AssetType.EQUITY, 1, 2, Decimal("0.00"), "EQUITY", False)),
        ("HISSE SENEDI", (AssetType.EQUITY, 1, 2, Decimal("0.00"), "EQUITY", False)),
    ]

    @classmethod
    def resolve_tefas_metadata(
        cls, fund_code: str, fund_title: str = "", fund_type: str = ""
    ) -> AssetTaxonomy:
        """Dynamically builds and caches taxonomy from TEFAS fund title / type string."""
        upper_code = fund_code.upper().strip()
        upper_text = f"{fund_title} {fund_type}".upper()

        for pattern, (
            a_type,
            buy_v,
            sell_v,
            stopaj,
            sector,
            is_var,
        ) in cls._TEFAS_CATEGORY_PATTERNS:
            if pattern in upper_text:
                tax = AssetTaxonomy(
                    asset_type=a_type,
                    valor_buy_days=buy_v,
                    valor_sell_days=sell_v,
                    stopaj_rate=stopaj,
                    tefas_cutoff_time=time(13, 30),
                    industry_sector=sector,
                    is_high_beta_variable=is_var,
                )
                cls._dynamic_cache[upper_code] = tax
                return tax

        # Default TEFAS fund fallback
        default_tax = AssetTaxonomy(
            asset_type=AssetType.TEFAS_FUND,
            valor_buy_days=1,
            valor_sell_days=2,
            stopaj_rate=Decimal("0.10"),
            tefas_cutoff_time=time(13, 30),
            industry_sector="FUNDS",
            is_high_beta_variable=False,
        )
        cls._dynamic_cache[upper_code] = default_tax
        return default_tax

    @classmethod
    def get_taxonomy(cls, asset_type: AssetType, asset_code: str = "") -> AssetTaxonomy:
        code_upper = asset_code.upper().strip()
        if code_upper in cls._dynamic_cache:
            return cls._dynamic_cache[code_upper]
        if code_upper in cls._asset_overrides:
            return cls._asset_overrides[code_upper]
        return cls._registry.get(
            asset_type, AssetTaxonomy(asset_type, 1, 2, Decimal("0.10"))
        )

    @classmethod
    def classify(cls, code: str) -> AssetType:
        code = code.upper().strip()
        base_code = code.split("/")[0]
        if code in cls._dynamic_cache:
            return cls._dynamic_cache[code].asset_type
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
        code_upper = asset_code.upper().strip()
        if code_upper in cls._dynamic_cache:
            return cls._dynamic_cache[code_upper]
        if code_upper in cls._asset_overrides:
            return cls._asset_overrides[code_upper]
        asset_type = cls.classify(code_upper)
        return cls.get_taxonomy(asset_type, code_upper)

    @classmethod
    def get_fund_asset_type(cls, code: str) -> AssetType:
        """Classify a fund code to its AssetType based on known prefix/suffix patterns."""
        code = code.upper().strip()
        if code in cls._dynamic_cache:
            return cls._dynamic_cache[code].asset_type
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
