import logging
from typing import Any

from src.core.models import AssetTaxonomy, MarketUniverseItem, TaxonomyPresetProfile

logger = logging.getLogger(__name__)

STANDARD_UNIVERSES: list[dict[str, Any]] = [
    {
        "id": "bist_30",
        "name": "BİST 30 Endeksi",
        "category": "BIST_EQUITY",
        "description": "Borsa İstanbul'un piyasa değeri ve likiditesi en yüksek 30 payı.",
        "assets": [
            "AKBNK",
            "ARCLK",
            "ASELS",
            "BIMAS",
            "EREGL",
            "FROTO",
            "GARAN",
            "GUBRF",
            "HEKTS",
            "KCHOL",
            "KOZAL",
            "KRDMD",
            "OYAKC",
            "PETKM",
            "PGSUS",
            "SAHOL",
            "SASA",
            "SISE",
            "TCELL",
            "THYAO",
            "TOASO",
            "TUPRS",
            "YKBNK",
            "ASTOR",
            "ENKAI",
            "KONTR",
            "ALARK",
            "ISCTR",
            "ODAS",
            "EKGYO",
        ],
    },
    {
        "id": "tefas_equity_leaders",
        "name": "TEFAS Hisse Senedi Yoğun Liderleri",
        "category": "TEFAS_FUND",
        "description": "0% Stopaj avantajlı, BIST hisse senedi yoğun lider yatırım fonları.",
        "assets": ["MAC", "TIE", "TTE", "YAS", "HKH", "IIH", "GMR", "ST1"],
    },
    {
        "id": "tefas_variable",
        "name": "TEFAS Değişken / Serbest Fonlar",
        "category": "TEFAS_FUND",
        "description": "Aktif yönetilen, çoklu varlık değişken fon sepeti.",
        "assets": ["TCD", "TI3", "IPB", "NRC", "EID", "ZPE", "BUY", "SUA"],
    },
    {
        "id": "defensive_macro",
        "name": "Defansif & Makro Koruma Sepeti",
        "category": "MIXED",
        "description": "Altın, Eurobond, Para Piyasası ve Döviz koruma sepeti.",
        "assets": ["GLD", "USD", "EUR", "TIV", "IPV", "PPF"],
    },
    {
        "id": "tefas_money_market",
        "name": "TEFAS Para Piyasası (Nakit / Likit)",
        "category": "TEFAS_FUND",
        "description": "T+0 valörlü, günlük getiri sağlayan para piyasası fonları.",
        "assets": ["TIV", "PPF", "TI1", "801", "802", "803"],
    },
    {
        "id": "precious_metals",
        "name": "Kıymetli Madenler (Altın & Gümüş)",
        "category": "COMMODITY_FX",
        "description": "Fiziki ve borsa işlem gören kıymetli madenler ve fonlar.",
        "assets": ["GLD", "ALTINS1", "GGK", "KZL", "OTJ"],
    },
]

STANDARD_TAXONOMY_PRESETS: dict[AssetTaxonomy, TaxonomyPresetProfile] = {
    AssetTaxonomy.BIST_EQUITY: TaxonomyPresetProfile(
        taxonomy=AssetTaxonomy.BIST_EQUITY,
        name="BİST Hisse Senedi Plato Önayarı",
        description="Borsa İstanbul hisse senetleri için optimize edilmiş, volatiliteye duyarlı plato parametreleri.",
        rsi_oversold=20,
        dip_buy_atr_multiplier=2.42,
        profit_take_atr_multiplier=4.35,
        profit_take_ratio=0.80,
        trailing_stop_atr_multiplier=2.25,
        sma_short=90,
        sma_long=165,
        cooldown_days=3,
        execution_model="INTRADAY_BAR",
        settlement_lag_days=2,
    ),
    AssetTaxonomy.TEFAS_VARIABLE: TaxonomyPresetProfile(
        taxonomy=AssetTaxonomy.TEFAS_VARIABLE,
        name="TEFAS Değişken / Hisse Yoğun Fon Plato Önayarı",
        description="Aktif yönetilen TEFAS fonları için valör ve trend gecikmelerine uyumlu plato parametreleri.",
        rsi_oversold=19,
        dip_buy_atr_multiplier=2.45,
        profit_take_atr_multiplier=4.55,
        profit_take_ratio=0.90,
        trailing_stop_atr_multiplier=2.40,
        sma_short=95,
        sma_long=160,
        cooldown_days=4,
        execution_model="FORWARD_NAV_T1",
        settlement_lag_days=2,
    ),
    AssetTaxonomy.DEFENSIVE_MACRO: TaxonomyPresetProfile(
        taxonomy=AssetTaxonomy.DEFENSIVE_MACRO,
        name="Defansif & Makro Koruma Plato Önayarı",
        description="Döviz, Altın ve Para Piyasası koruma sepeti için düşük düşüş ve yüksek kararlılık parametreleri.",
        rsi_oversold=22,
        dip_buy_atr_multiplier=2.40,
        profit_take_atr_multiplier=4.60,
        profit_take_ratio=0.85,
        trailing_stop_atr_multiplier=2.20,
        sma_short=85,
        sma_long=165,
        cooldown_days=4,
        execution_model="FORWARD_NAV_T1",
        settlement_lag_days=1,
    ),
    AssetTaxonomy.COMMODITY_METALS: TaxonomyPresetProfile(
        taxonomy=AssetTaxonomy.COMMODITY_METALS,
        name="Kıymetli Madenler Plato Önayarı",
        description="Altın, Gümüş ve Darphane sertifikaları için makro emtia trendi plato parametreleri.",
        rsi_oversold=21,
        dip_buy_atr_multiplier=2.42,
        profit_take_atr_multiplier=4.60,
        profit_take_ratio=0.85,
        trailing_stop_atr_multiplier=2.15,
        sma_short=90,
        sma_long=150,
        cooldown_days=4,
        execution_model="HYBRID_SETTLEMENT",
        settlement_lag_days=1,
    ),
}


class MarketUniverseProvider:
    """Provides curated and point-in-time universe definitions."""

    @classmethod
    def get_all_universes(cls) -> list[MarketUniverseItem]:
        results = []
        for u in STANDARD_UNIVERSES:
            results.append(
                MarketUniverseItem(
                    id=u["id"],
                    name=u["name"],
                    category=u["category"],
                    description=u["description"],
                    asset_count=len(u["assets"]),
                    assets=u["assets"],
                    default_rebalance_frequency=u.get(
                        "default_rebalance_frequency", "monthly"
                    ),
                )
            )
        return results

    @classmethod
    def get_universe_by_id(cls, universe_id: str) -> MarketUniverseItem | None:
        for u in cls.get_all_universes():
            if u.id == universe_id:
                return u
        return None

    @classmethod
    def get_taxonomy_presets(cls) -> list[TaxonomyPresetProfile]:
        return list(STANDARD_TAXONOMY_PRESETS.values())

    @classmethod
    def get_preset_by_taxonomy(
        cls, taxonomy: AssetTaxonomy | str
    ) -> TaxonomyPresetProfile | None:
        if isinstance(taxonomy, str):
            try:
                taxonomy = AssetTaxonomy(taxonomy)
            except ValueError:
                return None
        return STANDARD_TAXONOMY_PRESETS.get(taxonomy)
