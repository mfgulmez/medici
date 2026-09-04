import logging
import typing

from fastapi import APIRouter, Depends, HTTPException

from src.dashboard.deps import (
    get_portfolio_valuator,
    get_rebalancer,
    get_signal_service,
)
from src.dashboard.schemas import SignalAuditTrailResponse, SignalResponse

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/signals", response_model=list[SignalResponse])
async def get_signals(
    signal_service: typing.Any = Depends(get_signal_service),
) -> typing.Any:
    """Get active trading signals and rebalancing recommendations."""
    try:
        trading_results, rebalance_results = (
            signal_service.get_trading_signals_and_rebalance_orders()
        )

        return trading_results + rebalance_results

    except Exception as e:
        logger.error(f"Error fetching signals: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/signals/{signal_id}/audit-trail", response_model=SignalAuditTrailResponse)
async def get_signal_audit_trail(
    signal_id: str,
    signal_service: typing.Any = Depends(get_signal_service),
) -> typing.Any:
    """Get cryptographic parameter hash and trigger metrics audit trail for a signal."""
    try:
        audit = signal_service.get_signal_audit_trail(signal_id)
        if audit is None:
            raise HTTPException(
                status_code=404, detail="Sinyal denetim kaydı bulunamadı."
            )
        return audit
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching signal audit trail: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/rebalance")
async def check_rebalance(
    valuator: typing.Any = Depends(get_portfolio_valuator),
    rebalancer: typing.Any = Depends(get_rebalancer),
) -> typing.Any:
    """Manually check for drift and generate rebalancing orders."""
    try:
        summary = valuator.get_portfolio_summary()
        if summary.total_value == 0:
            return []

        orders = rebalancer.generate_rebalance_orders(summary)
        return [
            {
                "asset_code": o.asset_code,
                "action": o.action.value,
                "amount": str(o.amount),
                "current_weight": o.current_weight,
                "target_weight": o.target_weight,
                "reason": o.reason,
            }
            for o in orders
        ]
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")
