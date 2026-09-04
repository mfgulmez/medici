from __future__ import annotations

import logging
import math
import uuid
from dataclasses import dataclass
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
        baseline_daily_returns: list[float] | None = None,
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

        resolved_returns: list[float] = []
        if baseline_daily_returns is not None:
            resolved_returns = baseline_daily_returns
        elif study:
            if "baseline_daily_returns" in study and isinstance(
                study["baseline_daily_returns"], list
            ):
                resolved_returns = [float(r) for r in study["baseline_daily_returns"]]
            elif "daily_returns" in study and isinstance(study["daily_returns"], list):
                resolved_returns = [float(r) for r in study["daily_returns"]]
            elif "equity_curve" in study and isinstance(study["equity_curve"], list):
                eq = study["equity_curve"]
                if len(eq) >= 2:
                    resolved_returns = [
                        float((eq[i] - eq[i - 1]) / eq[i - 1])
                        for i in range(1, len(eq))
                        if eq[i - 1] > 0
                    ]
            elif "top_candidates" in study and study["top_candidates"]:
                cand = study["top_candidates"][0]
                if "daily_returns" in cand and isinstance(cand["daily_returns"], list):
                    resolved_returns = [float(r) for r in cand["daily_returns"]]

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
            baseline_daily_returns=resolved_returns,
        )
        self.repository.save(profile)
        logger.info(
            f"Promoted study {study_id} to STAGED profile {profile.id} ({name})"
        )
        return profile

    def activate_profile_with_retirement(
        self, profile_id: str, promoted_by: str | None = None
    ) -> tuple[StrategyProfile, int]:
        """
        Activates a strategy profile, invalidates model cache, and atomically
        retires superseded active signals for that asset taxonomy cluster.
        """
        success = self.repository.activate_profile(profile_id, promoted_by=promoted_by)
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

        # 1. Invalidate profile provider in-memory cache
        if self.profile_provider is not None:
            if hasattr(self.profile_provider, "invalidate_taxonomy"):
                self.profile_provider.invalidate_taxonomy(activated.taxonomy)
            elif hasattr(self.profile_provider, "clear_cache"):
                self.profile_provider.clear_cache()
            logger.info(
                f"Invalidated model cache for taxonomy {activated.taxonomy.value} after activating {profile_id}"
            )

        # 2. Retire superseded active signals in persistence for this taxonomy
        retired_count = 0
        adapter = getattr(self.repository, "adapter", None)
        if adapter and hasattr(adapter, "deactivate_active_signals_by_taxonomy"):
            retired_count = adapter.deactivate_active_signals_by_taxonomy(
                taxonomy=activated.taxonomy,
                exempt_profile_id=activated.id,
            )
            logger.info(
                f"Retired {retired_count} superseded active signals for taxonomy {activated.taxonomy.value} upon activating {profile_id}"
            )

        return activated, retired_count

    def activate_profile(
        self, profile_id: str, promoted_by: str | None = None
    ) -> StrategyProfile:
        """Activates a strategy profile."""
        activated, _ = self.activate_profile_with_retirement(
            profile_id, promoted_by=promoted_by
        )
        return activated

    def rollback_profile_with_retirement(
        self, taxonomy: AssetTaxonomy
    ) -> tuple[StrategyProfile, int]:
        """
        Rolls back to the previously active profile for taxonomy, invalidates cache,
        and retires superseded active signals for that taxonomy.
        """
        rolled_back = self.repository.rollback_profile(taxonomy)
        if not rolled_back:
            raise HTTPException(
                status_code=404,
                detail=f"No previous archived profile found for rollback on taxonomy '{taxonomy.value}'.",
            )

        # 1. Invalidate profile provider in-memory cache
        if self.profile_provider is not None:
            if hasattr(self.profile_provider, "invalidate_taxonomy"):
                self.profile_provider.invalidate_taxonomy(taxonomy)
            elif hasattr(self.profile_provider, "clear_cache"):
                self.profile_provider.clear_cache()
            logger.info(
                f"Invalidated model cache for taxonomy {taxonomy.value} after rollback"
            )

        # 2. Retire superseded active signals in persistence for this taxonomy
        retired_count = 0
        adapter = getattr(self.repository, "adapter", None)
        if adapter and hasattr(adapter, "deactivate_active_signals_by_taxonomy"):
            retired_count = adapter.deactivate_active_signals_by_taxonomy(
                taxonomy=taxonomy,
                exempt_profile_id=rolled_back.id,
            )
            logger.info(
                f"Retired {retired_count} superseded active signals for taxonomy {taxonomy.value} after rollback"
            )

        return rolled_back, retired_count

    def rollback_profile(self, taxonomy: AssetTaxonomy) -> StrategyProfile:
        """Rolls back to the previously active profile for taxonomy."""
        restored, _ = self.rollback_profile_with_retirement(taxonomy)
        return restored


@dataclass
class CircuitBreakerEvaluation:
    profile_id: str
    taxonomy: str
    is_tripped: bool
    tracking_error: float
    tracking_error_threshold: float
    drawdown: float
    max_drawdown_tolerance: float
    tripped_reason: str | None = None


class ModelDegradationCircuitBreaker:
    """Continuous model telemetry monitor enforcing Model Risk Governance (SR 11-7 / ADR 0018).

    Rules:
    1. Evaluates live returns vs backtest benchmark returns for active strategy profiles.
    2. Computes rolling tracking error: TE = sqrt(1/(N-1) * sum((r_live - r_backtest)^2)).
    3. Computes peak-to-trough live strategy drawdown.
    4. If tracking error > threshold (default: 2 * sigma_backtest) OR drawdown > tolerance:
       - Trips circuit breaker.
       - Demotes profile to ARCHIVED.
       - Deactivates active tactical signals for that taxonomy cluster.
    """

    def __init__(self, strategy_repository: Any, storage: Any = None):
        self.strategy_repository = strategy_repository
        self.storage = storage

    def evaluate_profile_health(
        self,
        profile: StrategyProfile,
        live_returns: list[float],
        backtest_returns: list[float],
        tracking_error_threshold: float = 0.05,
        max_drawdown_tolerance: float = 0.15,
    ) -> CircuitBreakerEvaluation:
        """Evaluates model performance metrics and automatically triggers degradation safeguards."""
        min_len = min(len(live_returns), len(backtest_returns))
        if min_len < 2:
            return CircuitBreakerEvaluation(
                profile_id=profile.id,
                taxonomy=profile.taxonomy.value,
                is_tripped=False,
                tracking_error=0.0,
                tracking_error_threshold=tracking_error_threshold,
                drawdown=0.0,
                max_drawdown_tolerance=max_drawdown_tolerance,
                tripped_reason=None,
            )

        diffs = [live_returns[i] - backtest_returns[i] for i in range(min_len)]
        mean_diff = sum(diffs) / min_len
        variance = sum((d - mean_diff) ** 2 for d in diffs) / (min_len - 1)
        te = math.sqrt(max(0.0, variance))

        # Calculate peak-to-trough drawdown
        cum = 1.0
        peak = 1.0
        max_dd = 0.0
        for r in live_returns:
            cum *= 1.0 + r
            if cum > peak:
                peak = cum
            dd = (peak - cum) / peak if peak > 0 else 0.0
            if dd > max_dd:
                max_dd = dd

        is_tripped = False
        reason = None

        if te > tracking_error_threshold:
            is_tripped = True
            reason = (
                f"Tracking error breach ({te:.4f} > {tracking_error_threshold:.4f})"
            )
        elif max_dd > max_drawdown_tolerance:
            is_tripped = True
            reason = f"Drawdown breach ({max_dd * 100:.1f}% > {max_drawdown_tolerance * 100:.1f}%)"

        if is_tripped:
            logger.warning(
                f"[CIRCUIT_BREAKER_TRIPPED] Strategy profile {profile.id} ({profile.taxonomy.value}) "
                f"tripped circuit breaker: {reason}. Archiving model and retiring active signals."
            )
            # Demote profile to ARCHIVED
            if hasattr(self.strategy_repository, "archive_profile"):
                self.strategy_repository.archive_profile(profile.id)
            elif hasattr(self.strategy_repository, "update_status"):
                self.strategy_repository.update_status(
                    profile.id, StrategyProfileStatus.ARCHIVED
                )

            # Deactivate active signals for this taxonomy
            if self.storage and hasattr(
                self.storage, "deactivate_active_signals_by_taxonomy"
            ):
                self.storage.deactivate_active_signals_by_taxonomy(profile.taxonomy)

        return CircuitBreakerEvaluation(
            profile_id=profile.id,
            taxonomy=profile.taxonomy.value,
            is_tripped=is_tripped,
            tracking_error=te,
            tracking_error_threshold=tracking_error_threshold,
            drawdown=max_dd,
            max_drawdown_tolerance=max_drawdown_tolerance,
            tripped_reason=reason,
        )

    def trip_and_demote_profile(self, profile_id: str, reason: str = "") -> bool:
        """Explicitly trips and demotes an active profile to ARCHIVED, purging active signals."""
        profile = self.strategy_repository.get_by_id(profile_id)
        if not profile:
            return False
        if hasattr(self.strategy_repository, "archive_profile"):
            self.strategy_repository.archive_profile(profile_id)
        elif hasattr(self.strategy_repository, "update_status"):
            self.strategy_repository.update_status(
                profile_id, StrategyProfileStatus.ARCHIVED
            )
        if self.storage and hasattr(
            self.storage, "deactivate_active_signals_by_taxonomy"
        ):
            self.storage.deactivate_active_signals_by_taxonomy(profile.taxonomy)
        return True
