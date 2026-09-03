from __future__ import annotations

import logging
import time
from datetime import UTC, datetime
from typing import Any

from src.core.models import (
    AssetTaxonomy,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.market.universes import MarketUniverseProvider
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.protocols import StrategyProfileProvider

logger = logging.getLogger(__name__)


class DatabaseStrategyProfileProvider(StrategyProfileProvider):
    """
    Resolves active strategy profiles from the persistence layer with in-memory caching,
    bounded staleness TTL (60s), explicit invalidation, and automatic fallback to standard taxonomy presets.
    """

    def __init__(
        self,
        repository: StrategyProfileRepository,
        cache_ttl_seconds: float = 60.0,
    ):
        self.repository = repository
        self.cache_ttl_seconds = cache_ttl_seconds
        self._cache: dict[AssetTaxonomy, StrategyProfile] = {}
        self._cache_timestamps: dict[AssetTaxonomy, float] = {}

    def get_profile_for_taxonomy(
        self, taxonomy: AssetTaxonomy
    ) -> StrategyProfile | None:
        """Fetch active strategy profile for taxonomy with TTL-aware caching and standard preset fallback."""
        now = time.time()
        if taxonomy in self._cache:
            ts = self._cache_timestamps.get(taxonomy, 0.0)
            if (now - ts) < self.cache_ttl_seconds:
                return self._cache[taxonomy]

        try:
            profile = self.repository.get_active_by_taxonomy(taxonomy)
            if profile is not None:
                self._cache[taxonomy] = profile
                self._cache_timestamps[taxonomy] = now
                return profile
        except Exception as e:
            logger.warning(f"Failed to fetch active profile for {taxonomy}: {e}")

        # Fallback to empirical standard preset
        preset = MarketUniverseProvider.get_preset_by_taxonomy(taxonomy)
        if preset is None:
            from src.market.universes import STANDARD_TAXONOMY_PRESETS

            preset = STANDARD_TAXONOMY_PRESETS[AssetTaxonomy.DEFENSIVE_MACRO]

        logger.info(
            f"No ACTIVE strategy profile found for taxonomy {taxonomy.value}. "
            f"Falling back to baseline preset '{preset.name}'."
        )

        fallback_params: dict[str, Any] = {
            "rsi_oversold": preset.rsi_oversold,
            "dip_buy_atr_multiplier": preset.dip_buy_atr_multiplier,
            "profit_take_atr_multiplier": preset.profit_take_atr_multiplier,
            "profit_take_ratio": preset.profit_take_ratio,
            "trailing_stop_atr_multiplier": preset.trailing_stop_atr_multiplier,
            "sma_short_period": preset.sma_short,
            "sma_long_period": preset.sma_long,
            "cooldown_days": preset.cooldown_days,
        }

        fallback_profile = StrategyProfile(
            id=f"preset_fallback_{taxonomy.value.lower()}",
            name=preset.name,
            taxonomy=taxonomy,
            status=StrategyProfileStatus.ACTIVE,
            params=fallback_params,
            created_at=datetime.now(UTC),
            promoted_at=datetime.now(UTC),
            promoted_by="SYSTEM_PRESET_FALLBACK",
        )
        self._cache[taxonomy] = fallback_profile
        self._cache_timestamps[taxonomy] = now
        return fallback_profile

    def invalidate_taxonomy(self, taxonomy: AssetTaxonomy) -> None:
        """Invalidate cached profile for a specific taxonomy cluster."""
        self._cache.pop(taxonomy, None)
        self._cache_timestamps.pop(taxonomy, None)

    def clear_cache(self) -> None:
        """Clear cached profiles and timestamps to force reload on next query."""
        self._cache.clear()
        self._cache_timestamps.clear()
