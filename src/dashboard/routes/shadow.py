import logging
from typing import Any

from fastapi import APIRouter, Request

from src.persistence.strategy_repository import (
    ShadowLedgerRepository,
    StrategyProfileRepository,
)
from src.services.shadow import ShadowTradingService

logger = logging.getLogger(__name__)

router = APIRouter()


def _get_shadow_repos(
    request: Request,
) -> tuple[StrategyProfileRepository, ShadowLedgerRepository]:
    adapter = getattr(request.app.state, "db_adapter", None)
    if not adapter:
        storage = getattr(request.app.state, "storage", None)
        if storage and hasattr(storage, "adapter"):
            adapter = storage.adapter
        elif storage:
            adapter = storage
        else:
            from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

            adapter = SQLiteAdapter("data/medici.db")

    return StrategyProfileRepository(adapter), ShadowLedgerRepository(adapter)


@router.get("/shadow/telemetry/{profile_id}")
async def get_shadow_telemetry(profile_id: str, request: Request) -> dict[str, Any]:
    """Get shadow trading telemetry, tracking error, and model drift report."""
    p_repo, s_repo = _get_shadow_repos(request)
    market = getattr(request.app.state, "market_service", None)
    service = ShadowTradingService(p_repo, s_repo, market)

    drift_report = service.evaluate_tracking_drift(profile_id)
    snapshots = s_repo.get_snapshots(profile_id, limit=30)
    trades = s_repo.get_trades(profile_id, limit=50)

    return {
        "profile_id": profile_id,
        "drift_report": {
            "is_drift_detected": drift_report.is_drift_detected,
            "current_tracking_error": drift_report.current_tracking_error,
            "max_tracking_error_threshold": drift_report.max_tracking_error_threshold,
            "average_slippage_pct": drift_report.average_slippage_pct,
            "days_evaluated": drift_report.days_evaluated,
            "recommendation": drift_report.recommendation,
        },
        "snapshots": [
            {
                "id": s.id,
                "snapshot_date": s.snapshot_date.isoformat(),
                "portfolio_value": float(s.portfolio_value),
                "cash_balance": float(s.cash_balance),
                "daily_return": s.daily_return,
                "tracking_error": s.tracking_error,
                "is_drift_detected": s.is_drift_detected,
            }
            for s in snapshots
        ],
        "trades": [
            {
                "id": t.id,
                "trade_date": t.trade_date.isoformat(),
                "asset_code": t.asset_code,
                "action": t.action,
                "quantity": t.quantity,
                "price": t.price,
                "simulated_price": t.simulated_price,
                "slippage_pct": t.slippage_pct,
                "amount": t.amount,
            }
            for t in trades
        ],
    }


@router.post("/shadow/cycle")
async def run_shadow_trading_cycle(request: Request) -> dict[str, Any]:
    """Trigger an execution cycle across all STAGED strategy profiles."""
    p_repo, s_repo = _get_shadow_repos(request)
    market = getattr(request.app.state, "market_service", None)
    service = ShadowTradingService(p_repo, s_repo, market)

    new_snaps = service.run_shadow_cycle()
    return {
        "status": "success",
        "snapshots_recorded": len(new_snaps),
    }
