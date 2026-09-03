import logging
import os
import typing

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.backtest.models import BacktestRequest, OptimizeRequest
from src.core.entitlements import (
    EntitlementManager,
    get_current_user_from_request,
    require_feature,
)
from src.dashboard.deps import (
    get_backtest_service,
    get_backtest_store,
    get_optimizer_store,
    get_storage,
)

logger = logging.getLogger(__name__)


router = APIRouter()


@router.get("/backtest/report/{report_name}")
def get_backtest_report(report_name: str) -> typing.Any:
    """Serve backtest HTML report."""
    import re
    from pathlib import Path

    if (
        not report_name
        or ".." in report_name
        or "/" in report_name
        or "\\" in report_name
    ):
        raise HTTPException(status_code=400, detail="Invalid report name.")

    safe_name = os.path.basename(report_name).strip()
    if not safe_name.endswith(".html") or not re.match(
        r"^[A-Za-z0-9_\-\.]+\.html$", safe_name
    ):
        raise HTTPException(status_code=400, detail="Only .html reports are allowed.")

    reports_dir = os.path.abspath(os.path.join(os.getcwd(), "data", "reports"))
    file_path = os.path.join(reports_dir, safe_name)

    try:
        resolved_path = Path(file_path).resolve()
        if not resolved_path.is_relative_to(Path(reports_dir).resolve()):
            raise HTTPException(status_code=400, detail="Invalid report path.")
    except (ValueError, OSError):
        raise HTTPException(status_code=400, detail="Invalid report path.")

    if not os.path.exists(file_path):
        fallback = os.path.join(os.getcwd(), safe_name)
        try:
            resolved_fallback = Path(fallback).resolve()
            if os.path.exists(fallback) and resolved_fallback.is_relative_to(
                Path(os.getcwd()).resolve()
            ):
                file_path = fallback
            else:
                raise HTTPException(status_code=404, detail="Rapor bulunamadı.")
        except (ValueError, OSError):
            raise HTTPException(status_code=404, detail="Rapor bulunamadı.")

    return FileResponse(file_path, media_type="text/html")


@router.post("/backtest/run")
def run_backtest(
    req: BacktestRequest,
    request: Request,
    backtest_service: typing.Any = Depends(get_backtest_service),
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    manager = EntitlementManager(storage)
    user = get_current_user_from_request(request)

    if req.run_walk_forward and not manager.check_feature_access(user, "walk_forward"):
        raise HTTPException(
            status_code=403,
            detail={
                "status": "error",
                "code": "FEATURE_LOCKED",
                "feature": "walk_forward",
                "required_tier": "pro",
                "message": "Walk-Forward Analysis is available on Pro tier.",
                "upgrade_url": "/billing",
            },
        )

    if req.run_monte_carlo and not manager.check_feature_access(user, "monte_carlo"):
        raise HTTPException(
            status_code=403,
            detail={
                "status": "error",
                "code": "FEATURE_LOCKED",
                "feature": "monte_carlo",
                "required_tier": "pro",
                "message": "Monte Carlo Stress Testing is available on Pro tier.",
                "upgrade_url": "/billing",
            },
        )

    allowed, count, limit = manager.check_and_increment_quota(
        user, "daily_backtests", cost=1
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "status": "error",
                "code": "TIER_QUOTA_EXCEEDED",
                "quota_key": "daily_backtests",
                "current_usage": count,
                "limit": limit,
                "message": f"Daily limit of {limit} backtests reached on your current tier. Upgrade to Pro for 50 daily runs.",
                "upgrade_url": "/billing",
            },
        )
    return backtest_service.run_backtest(req)


@router.post("/optimize/run")
def run_optimize(
    req: OptimizeRequest,
    request: Request,
    backtest_service: typing.Any = Depends(get_backtest_service),
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    manager = EntitlementManager(storage)
    user = get_current_user_from_request(request)

    if req.method in ("optuna", "bayesian"):
        if not manager.check_feature_access(user, "bayesian_optimization"):
            raise HTTPException(
                status_code=403,
                detail={
                    "status": "error",
                    "code": "FEATURE_LOCKED",
                    "feature": "bayesian_optimization",
                    "required_tier": "pro",
                    "message": "Bayesian (Optuna) parameter optimization is available on Pro tier.",
                    "upgrade_url": "/billing",
                },
            )

    allowed, count, limit = manager.check_and_increment_quota(
        user, "daily_backtests", cost=1
    )
    if not allowed:
        raise HTTPException(
            status_code=429,
            detail={
                "status": "error",
                "code": "TIER_QUOTA_EXCEEDED",
                "quota_key": "daily_backtests",
                "current_usage": count,
                "limit": limit,
                "message": f"Daily limit of {limit} backtests reached on your current tier. Upgrade to Pro for 50 daily runs.",
                "upgrade_url": "/billing",
            },
        )

    return backtest_service.run_optimization(req)


@router.get("/optimize/history")
def list_optimizer_history(
    limit: int = 20,
    store: typing.Any = Depends(get_optimizer_store),
) -> typing.Any:
    """List saved optimization studies from JSON store."""
    from src.backtest.result_store import _sanitize_floats

    return _sanitize_floats(
        {"status": "success", "results": store.list_results(limit=limit)}
    )


@router.get("/optimize/result/{result_id}")
def get_optimizer_result(
    result_id: str,
    store: typing.Any = Depends(get_optimizer_store),
) -> typing.Any:
    """Get full details of a saved optimization study."""
    from src.backtest.result_store import _sanitize_floats

    result = store.load(result_id)
    if not result:
        raise HTTPException(status_code=404, detail="Optimizasyon sonucu bulunamadı.")
    return _sanitize_floats({"status": "success", "result": result})


class RenameResultRequest(BaseModel):
    label: str = ""


@router.delete("/optimize/result/{result_id}")
def delete_optimizer_result(
    result_id: str,
    store: typing.Any = Depends(get_optimizer_store),
) -> typing.Any:
    """Delete a saved optimization study."""
    deleted = store.delete(result_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail="Silinecek optimizasyon sonucu bulunamadı."
        )
    return {
        "status": "success",
        "message": "Optimizasyon kaydı silindi.",
        "id": result_id,
    }


@router.patch("/optimize/result/{result_id}/rename")
@router.put("/optimize/result/{result_id}/rename")
def rename_optimizer_result(
    result_id: str,
    req: RenameResultRequest,
    store: typing.Any = Depends(get_optimizer_store),
) -> typing.Any:
    """Rename a saved optimization study."""
    renamed = store.rename(result_id, req.label)
    if not renamed:
        raise HTTPException(
            status_code=404,
            detail="Yeniden adlandırılacak optimizasyon sonucu bulunamadı.",
        )
    return {
        "status": "success",
        "message": "Optimizasyon kaydı yeniden adlandırıldı.",
        "id": result_id,
        "label": req.label,
    }


@router.get("/backtest/history")
def list_backtest_history(
    limit: int = 20,
    store: typing.Any = Depends(get_backtest_store),
) -> typing.Any:
    """List saved backtest results from JSON store."""
    from src.backtest.result_store import _sanitize_floats

    return _sanitize_floats(
        {"status": "success", "results": store.list_results(limit=limit)}
    )


@router.get("/backtest/result/{result_id}")
def get_backtest_result(
    result_id: str,
    store: typing.Any = Depends(get_backtest_store),
) -> typing.Any:
    """Get full details of a saved backtest result."""
    from src.backtest.result_store import _sanitize_floats

    result = store.load(result_id)
    if not result:
        raise HTTPException(status_code=404, detail="Backtest sonucu bulunamadı.")
    return _sanitize_floats(
        {"status": "success", "result": result.model_dump(mode="json")}
    )


@router.delete("/backtest/result/{result_id}")
def delete_backtest_result(
    result_id: str,
    store: typing.Any = Depends(get_backtest_store),
) -> typing.Any:
    """Delete a saved backtest result."""
    deleted = store.delete(result_id)
    if not deleted:
        raise HTTPException(
            status_code=404, detail="Silinecek backtest sonucu bulunamadı."
        )
    return {
        "status": "success",
        "message": "Backtest kaydı silindi.",
        "id": result_id,
    }


@router.patch("/backtest/result/{result_id}/rename")
@router.put("/backtest/result/{result_id}/rename")
def rename_backtest_result(
    result_id: str,
    req: RenameResultRequest,
    store: typing.Any = Depends(get_backtest_store),
) -> typing.Any:
    """Rename a saved backtest result."""
    renamed = store.rename(result_id, req.label)
    if not renamed:
        raise HTTPException(
            status_code=404, detail="Yeniden adlandırılacak backtest sonucu bulunamadı."
        )
    return {
        "status": "success",
        "message": "Backtest kaydı yeniden adlandırıldı.",
        "id": result_id,
        "label": req.label,
    }


@router.get("/backtest/compare")
def compare_backtest_results(
    id1: str,
    id2: str,
    store: typing.Any = Depends(get_backtest_store),
) -> typing.Any:
    """Compare two saved backtest results and return metric deltas."""
    from src.backtest.result_store import _sanitize_floats

    comparison = store.compare(id1, id2)
    if not comparison:
        raise HTTPException(
            status_code=404, detail="Karşılaştırılacak sonuçlar bulunamadı."
        )
    return _sanitize_floats({"status": "success", "comparison": comparison})


class CSVExportRequest(BaseModel):
    trades: list[dict[typing.Any, typing.Any]]


def _format_money(val: typing.Any) -> str:
    if val is None or val == "":
        return "0.00"
    try:
        from decimal import Decimal

        dec = Decimal(str(val))
        return f"{dec:.2f}"
    except Exception:
        return "0.00"


def _format_qty(val: typing.Any, asset_code: str) -> str:
    if val is None or val == "":
        return "0"
    try:
        from decimal import Decimal

        dec = Decimal(str(val))
        if dec % Decimal("1") == 0:
            return str(int(dec))
        return f"{dec:.6f}".rstrip("0").rstrip(".")
    except Exception:
        return str(val)


def _format_price(val: typing.Any) -> str:
    if val is None or val == "":
        return "0.00"
    try:
        from decimal import Decimal

        dec = Decimal(str(val))
        if dec < Decimal("1.0"):
            return f"{dec:.6f}".rstrip("0").rstrip(".")
        elif dec < Decimal("100.0"):
            return f"{dec:.4f}"
        else:
            return f"{dec:.2f}"
    except Exception:
        return str(val)


@router.post(
    "/backtest/export/csv",
    dependencies=[Depends(require_feature("trade_csv_export"))],
)
def export_trades_csv(req: CSVExportRequest) -> typing.Any:
    """Export trade log as CSV file download."""
    import csv
    import io

    from fastapi.responses import StreamingResponse

    from src.core.utils import sanitize_csv_cell

    def iter_csv() -> typing.Generator[bytes, None, None]:
        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            [
                "Trade Date",
                "Settlement Date",
                "Asset Code",
                "Action",
                "Quantity",
                "Price",
                "Commission",
                "Stopaj",
                "Net Proceeds",
                "P&L",
            ]
        )
        yield output.getvalue().encode("utf-8")
        output.seek(0)
        output.truncate(0)

        for t in req.trades:
            action = str(t.get("action", "")).upper()
            code = str(t.get("asset_code", ""))
            pnl_val = t.get("pnl")
            pnl_str = (
                _format_money(pnl_val)
                if (pnl_val is not None and pnl_val != "" and action == "SELL")
                else "0.00"
            )
            if action == "BUY":
                pnl_str = "0.00"

            writer.writerow(
                [
                    sanitize_csv_cell(str(t.get("trade_date", ""))[:10]),
                    sanitize_csv_cell(str(t.get("settlement_date", ""))[:10]),
                    sanitize_csv_cell(code),
                    sanitize_csv_cell(action),
                    sanitize_csv_cell(_format_qty(t.get("quantity", 0), code)),
                    sanitize_csv_cell(_format_price(t.get("execution_price", 0))),
                    sanitize_csv_cell(_format_money(t.get("commission", 0))),
                    sanitize_csv_cell(_format_money(t.get("stopaj", 0))),
                    sanitize_csv_cell(_format_money(t.get("net_proceeds", 0))),
                    sanitize_csv_cell(pnl_str),
                ]
            )
            yield output.getvalue().encode("utf-8")
            output.seek(0)
            output.truncate(0)

    return StreamingResponse(
        iter_csv(),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=backtest_trades.csv"},
    )


@router.get("/backtest/production-gate/{study_id}")
async def get_production_gate_report(study_id: str) -> typing.Any:
    """Evaluate 4-Gate institutional production readiness on an optimization study."""
    from src.services.backtest import BacktestService

    report = await BacktestService.evaluate_production_gate(study_id)
    return {
        "is_production_ready": report.is_production_ready,
        "dsr_p_value": report.dsr_p_value,
        "dsr_passed": report.dsr_passed,
        "wfe": report.wfe,
        "wfe_passed": report.wfe_passed,
        "plateau_breadth": report.plateau_breadth,
        "plateau_passed": report.plateau_passed,
        "cliff_risk": report.cliff_risk,
        "cliff_passed": report.cliff_passed,
        "trade_count": report.trade_count,
        "trade_count_passed": report.trade_count_passed,
        "rejection_reasons": report.rejection_reasons,
    }
