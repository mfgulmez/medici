import logging
import typing

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel

from src.core.entitlements import require_feature
from src.core.exceptions import (
    InsufficientFundsError,
    InvalidTradeError,
)
from src.dashboard.deps import (
    get_config,
    get_portfolio_tracker,
    get_portfolio_valuator,
    get_storage,
    get_sync_coordinator,
)
from src.dashboard.schemas import (
    PendingTradeResponse,
    SyncLogResponse,
    SyncStatusConfigResponse,
    SyncStatusResponse,
)

logger = logging.getLogger(__name__)


router = APIRouter()


class SyncConfigRequest(BaseModel):
    imap_host: str
    imap_port: int
    imap_username: str
    imap_password: str
    auto_apply_trades: bool
    email_sync_interval_minutes: int


class PasteSyncRequest(BaseModel):
    raw_text: str


@router.post("/sync/email", dependencies=[Depends(require_feature("imap_sync"))])
def run_email_sync(
    coordinator: typing.Any = Depends(get_sync_coordinator),
) -> typing.Any:
    """Manual trigger to pull İşBank email statements and reconcile."""
    try:
        result = coordinator.run_email_sync()

        report_dict = None
        if result.report:
            report_dict = {
                "new_holdings": [
                    {
                        "asset_code": h.asset_code,
                        "asset_type": h.asset_type.value,
                        "quantity": str(h.quantity),
                        "cost_basis": str(h.cost_basis),
                        "current_nav": str(h.current_nav),
                    }
                    for h in result.report.new_holdings
                ],
                "closed_holdings": result.report.closed_holdings,
                "quantity_diffs": [
                    {
                        "asset_code": d["asset_code"],
                        "parsed": str(d["parsed"]),
                        "local": str(d["local"]),
                        "diff": str(d["diff"]),
                    }
                    for d in result.report.quantity_diffs
                ],
                "cost_basis_diffs": [
                    {
                        "asset_code": d["asset_code"],
                        "parsed": str(d["parsed"]),
                        "local": str(d["local"]),
                        "diff": str(d["diff"]),
                    }
                    for d in result.report.cost_basis_diffs
                ],
                "cash_diff": str(result.report.cash_diff),
                "unmatched_trades": [
                    {
                        "asset_code": t.asset_code,
                        "asset_type": t.asset_type.value,
                        "action": t.action.value,
                        "quantity": str(t.quantity),
                        "price": str(t.price),
                        "date": t.date.isoformat(),
                        "notes": t.notes,
                    }
                    for t in result.report.unmatched_trades
                ],
            }

        return {
            "status": result.status,
            "timestamp": result.timestamp.isoformat(),
            "summary": result.summary,
            "errors": result.errors,
            "pending_trades_created": result.pending_trades_created,
            "report": report_dict,
        }
    except Exception as e:
        logger.error(f"Email Sync Error: {e}")
        raise HTTPException(
            status_code=500, detail=f"E-posta eşitlemesi hatası: {str(e)}"
        )


@router.post("/sync/upload")
async def upload_sync_file(
    file: UploadFile = File(...),
    coordinator: typing.Any = Depends(get_sync_coordinator),
) -> typing.Any:
    """Upload Excel/CSV/PDF statement to sync holdings and cash."""
    import os
    import re

    raw_filename = file.filename or "unknown"
    filename = os.path.basename(raw_filename)
    filename = re.sub(r"[^\w\.\-]", "_", filename)
    if not filename.lower().endswith((".xlsx", ".xls", ".csv", ".pdf", ".xml")):
        raise HTTPException(
            status_code=400,
            detail="Geçersiz dosya formatı. Yalnızca .xlsx, .xls, .csv, .pdf veya .xml desteklenir.",
        )
    try:
        contents = await file.read()
        if len(contents) > 10 * 1024 * 1024:  # 10 MB limit
            raise HTTPException(
                status_code=413, detail="Dosya boyutu çok büyük (Max: 10MB)."
            )

        result = coordinator.run_excel_sync(contents, filename)
        return {
            "status": result.status,
            "timestamp": result.timestamp.isoformat(),
            "summary": result.errors[0]
            if result.errors
            else "Dosya başarıyla eşitlendi.",
            "errors": result.errors,
            "pending_trades_created": result.pending_trades_created,
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Upload Sync Error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Dosya işlenirken hata oluştu: {str(e)}"
        )


@router.post("/sync/paste")
async def paste_sync_text(
    req: PasteSyncRequest,
    coordinator: typing.Any = Depends(get_sync_coordinator),
) -> typing.Any:
    """Sync holdings and cash balance from copy-pasted text."""
    try:
        result = coordinator.run_text_sync(req.raw_text)
        return {
            "status": result.status,
            "timestamp": result.timestamp.isoformat(),
            "summary": result.errors[0]
            if result.errors
            else "Metin başarıyla eşitlendi.",
            "errors": result.errors,
            "pending_trades_created": result.pending_trades_created,
        }
    except Exception as e:
        logger.error(f"Paste Sync Error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Metin eşitlemesi hatası: {str(e)}"
        )



@router.post(
    "/sync/browser",
    dependencies=[Depends(require_feature("live_browser_sync"))],
)
async def trigger_browser_sync(
    coordinator: typing.Any = Depends(get_sync_coordinator),
) -> typing.Any:
    """Trigger live Playwright browser sync process."""
    try:
        import asyncio

        result = await asyncio.to_thread(coordinator.run_browser_sync)
        return {
            "status": result.status,
            "timestamp": result.timestamp.isoformat(),
            "summary": result.errors[0]
            if result.errors
            else "Canlı tarayıcı eşitlemesi başarıyla tamamlandı.",
            "errors": result.errors,
            "pending_trades_created": result.pending_trades_created,
        }
    except Exception as e:
        logger.error(f"Browser Sync Error: {e}")
        raise HTTPException(
            status_code=500, detail=f"Tarayıcı eşitlemesi hatası: {str(e)}"
        )


@router.get("/sync/status", response_model=SyncStatusResponse)
async def get_sync_status(
    config: typing.Any = Depends(get_config), storage: typing.Any = Depends(get_storage)
) -> typing.Any:
    """Retrieve last sync log and settings."""
    try:
        logs = storage.get_sync_logs(limit=1)
        last_run = None
        if logs:
            log_item = logs[0]
            last_run = {
                "id": log_item.id,
                "source": log_item.source,
                "status": log_item.status,
                "started_at": log_item.started_at.isoformat(),
                "completed_at": log_item.completed_at.isoformat()
                if log_item.completed_at
                else None,
                "summary": log_item.summary,
                "error_detail": log_item.error_detail,
                "timestamp": log_item.started_at.isoformat(),
            }

        return {
            "last_run": last_run,
            "config": {
                "imap_host": config.sync.imap_host,
                "imap_port": config.sync.imap_port,
                "imap_username": config.sync.imap_username,
                "imap_password": "••••••••" if config.sync.imap_password else "",
                "auto_apply_trades": config.sync.auto_apply_trades,
                "email_sync_interval_minutes": config.sync.email_sync_interval_minutes,
            },
        }
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/sync/config", response_model=SyncStatusConfigResponse)
async def get_sync_config(config: typing.Any = Depends(get_config)) -> typing.Any:
    """Retrieve current sync and IMAP configuration."""
    try:
        return {
            "imap_host": config.sync.imap_host,
            "imap_port": config.sync.imap_port,
            "imap_username": config.sync.imap_username,
            "imap_password": "••••••••" if config.sync.imap_password else "",
            "auto_apply_trades": config.sync.auto_apply_trades,
            "email_sync_interval_minutes": config.sync.email_sync_interval_minutes,
        }
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/sync/history", response_model=list[SyncLogResponse])
async def get_sync_history(
    page: int = 1,
    limit: int = 20,
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    """Retrieve list of recent sync logs with pagination."""
    try:
        logs = storage.get_sync_logs(limit=page * limit)
        start = (page - 1) * limit
        end = start + limit
        paginated_logs = logs[start:end]
        return [
            {
                "id": log_item.id,
                "source": log_item.source,
                "status": log_item.status,
                "started_at": log_item.started_at.isoformat(),
                "completed_at": log_item.completed_at.isoformat()
                if log_item.completed_at
                else None,
                "summary": log_item.summary,
                "error_detail": log_item.error_detail,
                "timestamp": log_item.started_at.isoformat(),
            }
            for log_item in paginated_logs
        ]
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/sync/pending", response_model=list[PendingTradeResponse])
async def get_pending_trades(
    page: int = 1,
    limit: int = 50,
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    """Retrieve pending verification trades parsed from statements with pagination."""
    try:
        trades = storage.get_pending_trades()
        start = (page - 1) * limit
        end = start + limit
        paginated_trades = trades[start:end]
        return [
            {
                "id": t.id,
                "asset_code": t.asset_code,
                "asset_type": t.asset_type.value,
                "action": t.action.value,
                "quantity": str(t.quantity),
                "price": str(t.price),
                "date": t.date.isoformat(),
                "source": t.source,
                "status": t.status,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in paginated_trades
        ]
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.post("/sync/pending/{trade_id}/approve")
async def approve_pending_trade(
    trade_id: str,
    storage: typing.Any = Depends(get_storage),
    tracker: typing.Any = Depends(get_portfolio_tracker),
    valuator: typing.Any = Depends(get_portfolio_valuator),
) -> typing.Any:
    """Approve a pending trade and log it into trade history."""
    try:
        trades = storage.get_pending_trades()
        pending = None
        for t in trades:
            if t.id == trade_id:
                pending = t
                break

        if not pending:
            raise HTTPException(status_code=404, detail="Pending trade not found.")

        tracker.record_trade(
            asset_code=pending.asset_code,
            asset_type=pending.asset_type,
            action=pending.action,
            quantity=pending.quantity,
            price=pending.price,
            notes=f"Approved sync: {pending.source}",
            timestamp=pending.date,
            is_sync=True,
        )

        storage.update_pending_trade_status(trade_id, "approved")
        if valuator:
            valuator.invalidate_cache()
        return {
            "status": "success",
            "message": f"Trade {trade_id} approved and recorded.",
        }
    except (InsufficientFundsError, InvalidTradeError) as e:
        raise HTTPException(status_code=400, detail=str(e))
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Bad Request: {e}")
        raise HTTPException(status_code=400, detail="Geçersiz istek.")


@router.post("/sync/pending/{trade_id}/reject")
async def reject_pending_trade(
    trade_id: str,
    storage: typing.Any = Depends(get_storage),
    valuator: typing.Any = Depends(get_portfolio_valuator),
) -> typing.Any:
    """Reject a pending trade."""
    try:
        storage.update_pending_trade_status(trade_id, "rejected")
        if valuator:
            valuator.invalidate_cache()
        return {"status": "success", "message": f"Trade {trade_id} rejected."}
    except Exception as e:
        logger.error(f"Bad Request: {e}")
        raise HTTPException(status_code=400, detail="Geçersiz istek.")


@router.post("/sync/config")
@router.put("/sync/config")
async def save_sync_config(
    req: SyncConfigRequest, config: typing.Any = Depends(get_config)
) -> typing.Any:
    """Save IMAP and sync configuration."""
    try:
        config.sync.imap_host = req.imap_host
        config.sync.imap_port = req.imap_port
        config.sync.imap_username = req.imap_username
        if req.imap_password and req.imap_password != "••••••••":
            config.sync.imap_password = req.imap_password
        config.sync.auto_apply_trades = req.auto_apply_trades
        config.sync.email_sync_interval_minutes = req.email_sync_interval_minutes

        from src.core.config import save_config

        save_config(config, "data/config.json")
        return {"status": "success", "message": "Ayarlar kaydedildi."}
    except Exception as e:
        logger.error(f"Bad Request: {e}")
        raise HTTPException(status_code=400, detail="Geçersiz istek.")
