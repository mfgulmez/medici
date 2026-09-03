from __future__ import annotations

import logging
import uuid
from datetime import UTC, datetime
from typing import Any

from fastapi import HTTPException

from src.backtest.result_store import OptimizerResultStore
from src.core.models import (
    AssetTaxonomy,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.strategy_repository import StrategyProfileRepository
from src.signals.protocols import StrategyProfileProvider

logger = logging.getLogger(__name__)


class StrategyProfileService:
    """Service managing strategy profile promotion, model lifecycle, and activation."""

    def __init__(
        self,
        repository: StrategyProfileRepository,
        profile_provider: StrategyProfileProvider | None = None,
    ):
        self.repository = repository
        self.profile_provider = profile_provider

    def promote_study_to_profile(
        self,
        study_id: str,
        name: str,
        taxonomy: AssetTaxonomy,
        params: dict[str, Any] | None = None,
        dsr_p_value: float | None = None,
        plateau_breadth: float | None = None,
        cliff_risk: float | None = None,
        promoted_by: str | None = None,
    ) -> StrategyProfile:
        """Promotes an optimization study to a STAGED strategy profile."""
        opt_store = OptimizerResultStore()
        study = opt_store.load(study_id)

        target_params = params
        if not target_params and study:
            target_params = study.get("best_params", {})

        if not target_params:
            if not study:
                raise HTTPException(
                    status_code=404,
                    detail=f"Optimization study '{study_id}' not found and no params provided.",
                )
            raise HTTPException(
                status_code=400,
                detail="Optimization study does not contain best_params.",
            )

        resolved_dsr = (
            dsr_p_value
            if dsr_p_value is not None
            else (study.get("dsr_p_value") if study else None)
        )
        resolved_plateau = (
            plateau_breadth
            if plateau_breadth is not None
            else (study.get("plateau_breadth") if study else None)
        )
        resolved_cliff = (
            cliff_risk
            if cliff_risk is not None
            else (study.get("cliff_risk") if study else None)
        )

        profile = StrategyProfile(
            id=f"strat_{uuid.uuid4().hex[:10]}",
            name=name,
            taxonomy=taxonomy,
            status=StrategyProfileStatus.STAGED,
            source_study_id=study_id,
            params=target_params,
            dsr_p_value=resolved_dsr,
            wfe=None,
            plateau_breadth=resolved_plateau,
            cliff_risk=resolved_cliff,
            created_at=datetime.now(UTC),
            promoted_at=None,
            promoted_by=promoted_by,
        )
        self.repository.save(profile)
        logger.info(
            f"Promoted study {study_id} to STAGED profile {profile.id} ({name})"
        )
        return profile

    def activate_profile(
        self, profile_id: str, promoted_by: str | None = None
    ) -> StrategyProfile:
        """Activates a strategy profile."""
        success = self.repository.activate_profile(
            profile_id, promoted_by=promoted_by
        )
        if not success:
            raise HTTPException(
                status_code=404,
                detail=f"Strategy profile '{profile_id}' not found.",
            )
        activated = self.repository.get_by_id(profile_id)
        if not activated:
            raise HTTPException(
                status_code=500, detail="Failed to retrieve activated profile."
            )
        if self.profile_provider is not None:
            if hasattr(self.profile_provider, "invalidate_taxonomy"):
                self.profile_provider.invalidate_taxonomy(activated.taxonomy)
            elif hasattr(self.profile_provider, "clear_cache"):
                self.profile_provider.clear_cache()
            logger.info(
                f"Invalidated model cache for taxonomy {activated.taxonomy.value} after activating {profile_id}"
            )
        return activated

    def rollback_profile(self, taxonomy: AssetTaxonomy) -> StrategyProfile:
        """Rolls back to the previously active profile for taxonomy."""
        rolled_back = self.repository.rollback_profile(taxonomy)
        if not rolled_back:
            raise HTTPException(
                status_code=404,
                detail=f"No previous archived profile found for rollback on taxonomy '{taxonomy.value}'.",
            )
        if self.profile_provider is not None:
            if hasattr(self.profile_provider, "invalidate_taxonomy"):
                self.profile_provider.invalidate_taxonomy(taxonomy)
            elif hasattr(self.profile_provider, "clear_cache"):
                self.profile_provider.clear_cache()
            logger.info(
                f"Invalidated model cache for taxonomy {taxonomy.value} after rollback"
            )
        return rolled_back
