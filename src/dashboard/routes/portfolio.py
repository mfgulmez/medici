import logging
import typing
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from src.core.models import ModelPortfolio
from src.dashboard.deps import (
    get_model_portfolio_repo,
    get_portfolio_valuator,
    get_storage,
)
from src.dashboard.schemas import (
    BalanceResponse,
    BalanceSetRequest,
    BalanceSetResponse,
    ModelPortfolioCreateRequest,
    ModelPortfolioListResponse,
    ModelPortfolioResponse,
    PerformanceSnapshotResponse,
    PortfolioResponse,
    TradeItemResponse,
    TradeResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/portfolio", response_model=PortfolioResponse)
async def get_portfolio(
    valuator: typing.Any = Depends(get_portfolio_valuator),
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    """Get current portfolio summary."""
    try:
        summary = valuator.get_portfolio_summary()
        holdings = []
        for h in summary.holdings:
            holdings.append(
                {
                    "asset_code": h.asset_code,
                    "asset_type": h.asset_type.value,
                    "quantity": str(h.quantity),
                    "cost_basis": str(h.cost_basis),
                    "current_price": str(h.current_price),
                    "current_value": str(h.current_value),
                    "pnl": str(h.pnl),
                    "pnl_pct": h.pnl_pct,
                    "weight": h.weight,
                    "net_pnl": str(h.net_pnl),
                    "net_pnl_pct": h.net_pnl_pct,
                    "buy_valor_days": h.buy_valor_days,
                    "sell_valor_days": h.sell_valor_days,
                    "stopaj_rate": h.stopaj_rate,
                }
            )

        pending_settlements = storage.get_pending_settlements()
        return PortfolioResponse(
            total_value=str(summary.total_value),
            total_cost=str(summary.total_cost),
            total_return=str(summary.total_return),
            total_return_pct=summary.total_return_pct,
            holdings=typing.cast(list[typing.Any], holdings),
            allocation=summary.allocation,
            cash_balance=str(summary.cash_balance),
            pending_cash=str(getattr(summary, "pending_cash", Decimal("0"))),
            pending_settlements=pending_settlements,
        )
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/portfolio/valor-timeline")
async def get_valor_timeline(
    valuator: typing.Any = Depends(get_portfolio_valuator),
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    """Get multi-day settled and unsettled valör timeline."""
    try:
        from datetime import date

        from src.execution.valor_clearing import ValorClearingQueue, ValorEarmark

        summary = valuator.get_portfolio_summary()

        cash = (
            summary.cash_balance if hasattr(summary, "cash_balance") else Decimal("0")
        )
        queue = ValorClearingQueue(settled_cash=cash)

        if hasattr(storage, "get_pending_settlements"):
            pending = storage.get_pending_settlements()
            for p in pending:
                if isinstance(p, dict):
                    val_date_str = p.get("settlement_date", "")
                    val_date = (
                        date.fromisoformat(val_date_str)
                        if val_date_str
                        else date.today()
                    )
                    amt = Decimal(str(p.get("amount", 0)))
                    p_id = str(p.get("id", ""))
                    t_id = str(p.get("trade_id", ""))
                    ticker = str(p.get("asset_code", ""))
                else:
                    val_date = getattr(p, "settlement_date", date.today())
                    amt = getattr(p, "amount", Decimal("0"))
                    p_id = str(getattr(p, "id", ""))
                    t_id = str(getattr(p, "trade_id", ""))
                    ticker = str(getattr(p, "asset_code", ""))

                queue._earmarks[p_id] = ValorEarmark(
                    id=p_id,
                    sell_order_id=t_id,
                    ticker=ticker,
                    amount=amt,
                    trade_date=date.today(),
                    value_date=val_date,
                )

        return queue.get_valor_timeline()
    except Exception as e:
        logger.error(f"Error computing valor timeline: {e}")
        raise HTTPException(
            status_code=500, detail="Valör zaman çizelgesi hesaplanamadı."
        )


@router.get("/performance", response_model=list[PerformanceSnapshotResponse])
async def get_performance(
    days: int = 30, storage: typing.Any = Depends(get_storage)
) -> typing.Any:
    """Get portfolio performance history for charting."""
    try:
        snapshots = storage.get_portfolio_snapshots()
        snapshots.sort(key=lambda s: s.timestamp)
        recent_snapshots = snapshots[-days:] if days > 0 else snapshots
        result = []
        for snap in recent_snapshots:
            result.append(
                {
                    "timestamp": snap.timestamp.isoformat(),
                    "total_value": str(snap.total_value),
                    "daily_pnl": str(snap.daily_pnl),
                }
            )
        return result
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/balance", response_model=BalanceResponse)
async def get_balance(storage: typing.Any = Depends(get_storage)) -> typing.Any:
    """Get current portfolio cash balance."""
    try:
        return {"balance": str(storage.get_cash_balance())}
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.post("/balance", response_model=BalanceSetResponse)
@router.put("/balance", response_model=BalanceSetResponse)
async def set_balance(
    data: BalanceSetRequest, storage: typing.Any = Depends(get_storage)
) -> typing.Any:
    """Set portfolio cash balance."""
    try:
        new_balance = Decimal(str(data.amount))
        if new_balance < 0:
            raise ValueError("Bakiye negatif olamaz.")
        storage.set_cash_balance(new_balance)
        return {"status": "success", "balance": str(new_balance)}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


from datetime import UTC

from src.core.models import AssetType, TradeAction
from src.dashboard.deps import get_portfolio_tracker
from src.dashboard.schemas import TradeRequest


@router.post("/trades", status_code=201, response_model=TradeResponse)
async def record_trade(
    trade: TradeRequest, tracker: typing.Any = Depends(get_portfolio_tracker)
) -> typing.Any:
    """Log a manual trade."""
    try:
        from datetime import datetime

        dt = None
        if trade.timestamp:
            # handle formats like YYYY-MM-DD or ISO
            if "T" in trade.timestamp:
                dt = datetime.fromisoformat(trade.timestamp.replace("Z", "+00:00"))
            else:
                dt = datetime.strptime(trade.timestamp, "%Y-%m-%d").replace(tzinfo=UTC)

        new_trade = tracker.record_trade(
            asset_code=trade.asset_code,
            asset_type=AssetType(trade.asset_type),
            action=TradeAction(trade.action),
            quantity=Decimal(trade.quantity),
            price=Decimal(trade.price),
            notes=trade.notes,
            timestamp=dt,
        )
        return {
            "status": "success",
            "trade_id": new_trade.id
            if hasattr(new_trade, "id")
            else getattr(new_trade, "trade_id", "unknown"),
        }
    except ValueError as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        import traceback

        traceback.print_exc()
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/trades", response_model=list[TradeItemResponse])
async def get_trades_list(
    page: int = 1,
    limit: int = 50,
    tracker: typing.Any = Depends(get_portfolio_tracker),
) -> typing.Any:
    """Get historical trades with pagination."""
    try:
        trades = tracker.get_trade_history()
        start = (page - 1) * limit
        end = start + limit
        paginated_trades = trades[start:end]
        return [
            {
                "id": getattr(t, "id", None) or getattr(t, "trade_id", None),
                "asset_code": t.asset_code,
                "asset_type": t.asset_type.value,
                "action": t.action.value,
                "quantity": str(t.quantity),
                "price": str(t.price),
                "timestamp": t.date.isoformat()
                if hasattr(t, "date") and t.date
                else (
                    t.timestamp.isoformat()
                    if hasattr(t, "timestamp") and t.timestamp
                    else None
                ),
                "notes": getattr(t, "notes", ""),
            }
            for t in paginated_trades
        ]
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


class KillSwitchRequest(BaseModel):
    tripped: bool
    reason: str | None = None
    tripped_by: str | None = None


from src.portfolio.kill_switch import KillSwitchManager

_global_kill_switch = KillSwitchManager()


def _get_kill_switch(request: Request) -> KillSwitchManager:
    ks = getattr(request.app.state, "kill_switch", None)
    if isinstance(ks, KillSwitchManager):
        return ks
    return _global_kill_switch


@router.get("/portfolio/kill-switch")
async def get_kill_switch_status(request: Request) -> dict[str, typing.Any]:
    """Get current emergency kill-switch status."""
    ks = _get_kill_switch(request)
    state = ks.get_state()
    return {
        "is_tripped": state.is_tripped,
        "tripped_at": (state.tripped_at.isoformat() if state.tripped_at else None),
        "tripped_by": state.tripped_by,
        "reason": state.reason,
    }


@router.post("/portfolio/kill-switch")
async def set_kill_switch_status(
    req: KillSwitchRequest, request: Request
) -> dict[str, typing.Any]:
    """Trip or reset the emergency kill-switch."""
    ks = _get_kill_switch(request)
    if req.tripped:
        state = ks.trip(
            reason=req.reason or "Emergency Trip", tripped_by=req.tripped_by
        )
    else:
        state = ks.reset()

    return {
        "status": "success",
        "is_tripped": state.is_tripped,
        "tripped_at": (state.tripped_at.isoformat() if state.tripped_at else None),
        "tripped_by": state.tripped_by,
        "reason": state.reason,
    }


def _to_model_portfolio_response(mp: ModelPortfolio) -> ModelPortfolioResponse:
    return ModelPortfolioResponse(
        id=mp.id,
        name=mp.name,
        source_study_id=mp.source_study_id,
        taxonomy_bounds=mp.taxonomy_bounds,
        asset_weights=mp.asset_weights,
        rebalance_drift_threshold=mp.rebalance_drift_threshold,
        is_active=mp.is_active,
        created_at=mp.created_at.isoformat()
        if hasattr(mp.created_at, "isoformat")
        else str(mp.created_at),
        updated_at=mp.updated_at.isoformat()
        if hasattr(mp.updated_at, "isoformat")
        else str(mp.updated_at),
    )


@router.get("/portfolio/model-portfolios", response_model=ModelPortfolioListResponse)
async def list_model_portfolios(
    repo: typing.Any = Depends(get_model_portfolio_repo),
) -> typing.Any:
    """List all model portfolios with active indicator."""
    portfolios = repo.list_all()
    active = repo.get_active()
    return ModelPortfolioListResponse(
        items=[_to_model_portfolio_response(p) for p in portfolios],
        active_portfolio_id=active.id if active else None,
    )


@router.post("/portfolio/model-portfolios", response_model=ModelPortfolioResponse)
async def create_model_portfolio(
    req: ModelPortfolioCreateRequest,
    repo: typing.Any = Depends(get_model_portfolio_repo),
) -> typing.Any:
    """Create a new model portfolio."""
    import uuid

    mp = ModelPortfolio(
        id=f"mp_{uuid.uuid4().hex[:8]}",
        name=req.name,
        source_study_id=req.source_study_id,
        taxonomy_bounds=req.taxonomy_bounds,
        asset_weights=req.asset_weights,
        rebalance_drift_threshold=req.rebalance_drift_threshold,
        is_active=req.is_active,
    )
    repo.save(mp)
    if req.is_active:
        repo.activate(mp.id)
        mp = repo.get(mp.id) or mp

    return _to_model_portfolio_response(mp)


@router.get(
    "/portfolio/model-portfolios/active",
    response_model=ModelPortfolioResponse | None,
)
async def get_active_model_portfolio(
    repo: typing.Any = Depends(get_model_portfolio_repo),
) -> typing.Any:
    """Get the currently active model portfolio."""
    active = repo.get_active()
    if not active:
        return None
    return _to_model_portfolio_response(active)


@router.post("/portfolio/model-portfolios/{portfolio_id}/activate")
async def activate_model_portfolio(
    portfolio_id: str,
    repo: typing.Any = Depends(get_model_portfolio_repo),
) -> dict[str, typing.Any]:
    """Atomically activate the specified model portfolio."""
    existing = repo.get(portfolio_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Model portfolio not found")
    repo.activate(portfolio_id)
    return {"status": "success", "active_portfolio_id": portfolio_id}


@router.delete("/portfolio/model-portfolios/{portfolio_id}")
async def delete_model_portfolio(
    portfolio_id: str,
    repo: typing.Any = Depends(get_model_portfolio_repo),
) -> dict[str, typing.Any]:
    """Delete a model portfolio."""
    existing = repo.get(portfolio_id)
    if not existing:
        raise HTTPException(status_code=404, detail="Model portfolio not found")
    repo.delete(portfolio_id)
    return {"status": "success", "deleted_portfolio_id": portfolio_id}
