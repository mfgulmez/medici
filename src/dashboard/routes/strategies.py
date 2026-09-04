import logging
from typing import Any

from fastapi import APIRouter, Request
from pydantic import BaseModel

from src.core.models import AssetTaxonomy, StrategyProfileStatus
from src.persistence.strategy_repository import StrategyProfileRepository
from src.services.strategies import StrategyProfileService

logger = logging.getLogger(__name__)

router = APIRouter()


class PromoteStudyRequest(BaseModel):
    name: str
    taxonomy: AssetTaxonomy
    params: dict[str, Any] | None = None
    dsr_p_value: float | None = None
    plateau_breadth: float | None = None
    cliff_risk: float | None = None


def _get_strategy_repo(request: Request) -> StrategyProfileRepository:
    repo = getattr(request.app.state, "strategy_profile_repo", None)
    if isinstance(repo, StrategyProfileRepository):
        return repo
    repo = getattr(request.app.state, "strategy_repo", None)
    if isinstance(repo, StrategyProfileRepository):
        return repo
    storage = getattr(request.app.state, "storage", None)
    if storage and hasattr(storage, "adapter"):
        return StrategyProfileRepository(storage.adapter)
    from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

    adapter = SQLiteAdapter("data/medici.db")
    return StrategyProfileRepository(adapter)


def _get_strategy_service(request: Request) -> StrategyProfileService:
    service = getattr(request.app.state, "strategy_profile_service", None)
    if isinstance(service, StrategyProfileService):
        return service
    repo = _get_strategy_repo(request)
    profile_provider = getattr(request.app.state, "profile_provider", None)
    return StrategyProfileService(repo, profile_provider=profile_provider)


@router.post("/strategies/promote/{study_id}")
async def promote_study_to_profile(
    study_id: str, req: PromoteStudyRequest, request: Request
) -> dict[str, Any]:
    """Promote a vetted optimization study to a STAGED Strategy Profile."""
    service = _get_strategy_service(request)
    profile = service.promote_study_to_profile(
        study_id=study_id,
        name=req.name,
        taxonomy=req.taxonomy,
        params=req.params,
        dsr_p_value=req.dsr_p_value,
        plateau_breadth=req.plateau_breadth,
        cliff_risk=req.cliff_risk,
    )

    return {
        "status": "success",
        "message": f"Optimization study '{study_id}' promoted to STAGED profile '{profile.name}'.",
        "profile": {
            "id": profile.id,
            "name": profile.name,
            "taxonomy": profile.taxonomy.value,
            "status": profile.status.value,
            "params": profile.params,
            "source_study_id": profile.source_study_id,
            "dsr_p_value": profile.dsr_p_value,
            "plateau_breadth": profile.plateau_breadth,
            "cliff_risk": profile.cliff_risk,
            "created_at": profile.created_at.isoformat(),
        },
    }


@router.get("/strategies/profiles")
async def list_strategy_profiles(
    request: Request,
    taxonomy: AssetTaxonomy | None = None,
    status: StrategyProfileStatus | None = None,
) -> list[dict[str, Any]]:
    """List strategy profiles filtered by taxonomy or status."""
    repo = _get_strategy_repo(request)
    profiles = repo.list_profiles(taxonomy=taxonomy, status=status)
    return [
        {
            "id": p.id,
            "name": p.name,
            "taxonomy": p.taxonomy.value,
            "status": p.status.value,
            "params": p.params,
            "source_study_id": p.source_study_id,
            "dsr_p_value": p.dsr_p_value,
            "plateau_breadth": p.plateau_breadth,
            "cliff_risk": p.cliff_risk,
            "created_at": p.created_at.isoformat(),
            "promoted_at": p.promoted_at.isoformat() if p.promoted_at else None,
            "promoted_by": p.promoted_by,
        }
        for p in profiles
    ]


@router.post("/strategies/activate/{profile_id}")
async def activate_strategy_profile(
    profile_id: str, request: Request
) -> dict[str, Any]:
    """Activate a strategy profile, archiving previous profile and retiring superseded active signals."""
    service = _get_strategy_service(request)
    activated, retired_count = service.activate_profile_with_retirement(profile_id)
    return {
        "status": "success",
        "message": f"Strategy profile '{activated.name}' is now ACTIVE. Retired {retired_count} stale signals.",
        "retired_signals_count": retired_count,
        "profile": {
            "id": activated.id,
            "name": activated.name,
            "taxonomy": activated.taxonomy.value,
            "status": activated.status.value,
            "params": activated.params,
            "promoted_at": (
                activated.promoted_at.isoformat() if activated.promoted_at else None
            ),
        },
    }


@router.post("/strategies/rollback/{taxonomy}")
async def rollback_strategy_profile(
    taxonomy: AssetTaxonomy, request: Request
) -> dict[str, Any]:
    """Roll back to the previous active strategy profile for taxonomy and retire superseded signals."""
    service = _get_strategy_service(request)
    restored, retired_count = service.rollback_profile_with_retirement(taxonomy)
    return {
        "status": "success",
        "message": f"Successfully rolled back taxonomy '{taxonomy.value}' to profile '{restored.name}'. Retired {retired_count} stale signals.",
        "retired_signals_count": retired_count,
        "profile": {
            "id": restored.id,
            "name": restored.name,
            "taxonomy": restored.taxonomy.value,
            "status": restored.status.value,
            "params": restored.params,
        },
    }


@router.get("/strategies/circuit-breakers")
async def get_circuit_breakers_status(request: Request) -> list[dict[str, Any]]:
    """Get real-time degradation circuit breaker health telemetry for all active strategy profiles."""
    repo = _get_strategy_repo(request)
    storage = getattr(request.app.state, "storage", None)
    active_profiles = repo.list_profiles(status=StrategyProfileStatus.ACTIVE)

    from src.services.strategies import ModelDegradationCircuitBreaker

    breaker = ModelDegradationCircuitBreaker(strategy_repository=repo, storage=storage)

    snapshots = (
        storage.get_portfolio_snapshots()
        if (storage and hasattr(storage, "get_portfolio_snapshots"))
        else []
    )
    live_returns: list[float] = []
    if len(snapshots) >= 2:
        sorted_snaps = sorted(snapshots, key=lambda s: s.timestamp)
        for i in range(1, len(sorted_snaps)):
            prev = float(sorted_snaps[i - 1].total_value)
            curr = float(sorted_snaps[i].total_value)
            if prev > 0:
                live_returns.append((curr - prev) / prev)

    results = []
    for p in active_profiles:
        eval_res = breaker.evaluate_profile_health(
            profile=p,
            live_returns=live_returns,
            backtest_returns=p.baseline_daily_returns or [],
        )
        results.append(
            {
                "profile_id": eval_res.profile_id,
                "taxonomy": eval_res.taxonomy,
                "is_tripped": eval_res.is_tripped,
                "tracking_error": eval_res.tracking_error,
                "tracking_error_threshold": eval_res.tracking_error_threshold,
                "drawdown": eval_res.drawdown,
                "max_drawdown_tolerance": eval_res.max_drawdown_tolerance,
                "tripped_reason": eval_res.tripped_reason,
            }
        )
    return results
