import logging
import os
import typing

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.backtest.models import BacktestRequest, OptimizeRequest
from src.dashboard.deps import get_backtest_service, get_backtest_store

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/backtest/report/{report_name}")
def get_backtest_report(report_name: str) -> typing.Any:
    """Serve backtest HTML report."""
    if ".." in report_name or "/" in report_name or "\\" in report_name:
        raise HTTPException(status_code=400, detail="Invalid report name.")

    safe_name = os.path.basename(report_name)
    if not safe_name.endswith(".html"):
        raise HTTPException(status_code=400, detail="Only .html reports are allowed.")

    reports_dir = os.path.abspath(os.path.join(os.getcwd(), "data", "reports"))
    file_path = os.path.join(reports_dir, safe_name)

    if not os.path.exists(file_path):
        fallback = os.path.join(os.getcwd(), safe_name)
        if os.path.exists(fallback):
            file_path = fallback
        else:
            raise HTTPException(status_code=404, detail="Rapor bulunamadı.")

    return FileResponse(file_path, media_type="text/html")


@router.post("/backtest/run")
def run_backtest(
    req: BacktestRequest, backtest_service: typing.Any = Depends(get_backtest_service)
) -> typing.Any:
    return backtest_service.run_backtest(req)


@router.post("/optimize/run")
def run_optimize(
    req: OptimizeRequest, backtest_service: typing.Any = Depends(get_backtest_service)
) -> typing.Any:
    return backtest_service.run_optimization(req)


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


@router.post("/backtest/export/csv")
def export_trades_csv(req: CSVExportRequest) -> typing.Any:
    """Export trade log as CSV file download."""
    import csv
    import io

    from fastapi.responses import StreamingResponse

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
            writer.writerow(
                [
                    t.get("trade_date", ""),
                    t.get("settlement_date", ""),
                    t.get("asset_code", ""),
                    t.get("action", ""),
                    t.get("quantity", 0),
                    t.get("execution_price", 0),
                    t.get("commission", 0),
                    t.get("stopaj", 0),
                    t.get("net_proceeds", 0),
                    t.get("pnl", ""),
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
