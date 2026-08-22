import logging
from typing import Any

from src.core.models import MarketUniverseItem

logger = logging.getLogger(__name__)

STANDARD_UNIVERSES: list[dict[str, Any]] = [
    {
        "id": "bist_30",
        "name": "BİST 30 Endeksi",
        "category": "BIST_EQUITY",
        "description": "Borsa İstanbul'un piyasa değeri ve likiditesi en yüksek 30 payı.",
        "assets": [
            "AKBNK", "ARCLK", "ASELS", "BIMAS", "EREGL", "FROTO", "GARAN", "GUBRF",
            "HEKTS", "KCHOL", "KOZAL", "KRDMD", "OYAKC", "PETKM", "PGSUS", "SAHOL",
            "SASA", "SISE", "TCELL", "THYAO", "TOASO", "TUPRS", "YKBNK", "ASTOR",
            "ENKAI", "KONTR", "ALARK", "ISCTR", "ODAS", "EKGYO"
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
                    default_rebalance_frequency=u.get("default_rebalance_frequency", "monthly"),
                )
            )
        return results

    @classmethod
    def get_universe_by_id(cls, universe_id: str) -> MarketUniverseItem | None:
        for u in cls.get_all_universes():
            if u.id == universe_id:
                return u
        return None
