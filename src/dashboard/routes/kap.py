import json
import logging
import os
import typing

from fastapi import APIRouter, Depends, HTTPException

from src.dashboard.deps import get_kap_adapter, get_kap_analyzer, get_storage
from src.dashboard.schemas import KapDisclosureResponse

logger = logging.getLogger(__name__)

router = APIRouter()


def _read_raw_kap_disclosures(code: str) -> list[dict[str, typing.Any]]:
    raw_dir = os.path.join("data", "raw", "kap")
    if not os.path.exists(raw_dir):
        return []

    results = []
    for filename in sorted(os.listdir(raw_dir), reverse=True):
        if not filename.endswith(".json"):
            continue
        filepath = os.path.join(raw_dir, filename)
        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
                for item in data:
                    raw_codes = item.get("stockCodes")
                    if raw_codes is None:
                        raw_codes = ""
                    stock_codes = [
                        c.strip().upper() for c in raw_codes.split(",") if c.strip()
                    ]
                    if code.upper() in stock_codes:
                        results.append(item)
        except Exception as _e:
            pass

    results.sort(key=lambda x: int(x.get("disclosureIndex", 0)), reverse=True)
    return results


@router.get("/kap/raw")
async def get_raw_kap_disclosures(code: str) -> typing.Any:
    """Fetch raw KAP disclosures for a specific stock code from the Data Lake."""
    try:
        return _read_raw_kap_disclosures(code)
    except Exception as e:
        logger.error(f"API Error in raw KAP fetch: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/kap/raw/codes", response_model=list[str])
async def get_raw_kap_codes() -> typing.Any:
    """Fetch all unique stock codes that have raw KAP disclosures in the Data Lake."""
    try:
        raw_dir = os.path.join("data", "raw", "kap")
        if not os.path.exists(raw_dir):
            return []

        codes = set()
        for filename in sorted(os.listdir(raw_dir), reverse=True):
            if not filename.endswith(".json"):
                continue
            filepath = os.path.join(raw_dir, filename)
            try:
                with open(filepath, encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        raw_codes = item.get("stockCodes")
                        if raw_codes:
                            for c in raw_codes.split(","):
                                if c.strip():
                                    codes.add(c.strip().upper())
            except Exception as _e:
                pass
        return list(codes)
    except Exception as e:
        logger.error(f"API Error in raw KAP codes fetch: {e}")
        return []


@router.get("/kap/disclosures", response_model=list[KapDisclosureResponse])
async def get_kap_disclosures(
    limit: int = 50, storage: typing.Any = Depends(get_storage)
) -> typing.Any:
    """Get recently processed KAP disclosures."""
    try:
        if not storage:
            return []
        discs = storage.get_kap_disclosures(limit)
        return [
            {
                "id": d.id,
                "disclosure_index": d.disclosure_index,
                "stock_code": d.stock_code,
                "company_name": d.company_name,
                "subject": d.subject,
                "summary": d.summary,
                "publish_date": d.publish_date.isoformat(),
                "disclosure_class": d.disclosure_class,
                "event_type": d.event_type,
                "sentiment": d.sentiment,
                "impact_score": d.impact_score,
                "summary_tr": d.summary_tr,
                "urgency": d.urgency,
                "is_processed": d.is_processed,
            }
            for d in discs
        ]
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


from src.dashboard.deps import (
    get_market_service,
    get_notification_service,
    get_portfolio_valuator,
    get_signal_engine,
)


@router.post("/kap/check")
async def trigger_kap_check(
    kap_adapter: typing.Any = Depends(get_kap_adapter),
    kap_analyzer: typing.Any = Depends(get_kap_analyzer),
    storage: typing.Any = Depends(get_storage),
    engine: typing.Any = Depends(get_signal_engine),
    valuator: typing.Any = Depends(get_portfolio_valuator),
    market_service: typing.Any = Depends(get_market_service),
    notification_service: typing.Any = Depends(get_notification_service),
) -> typing.Any:
    """Manually trigger KAP disclosure check for portfolio companies and active IPOs."""
    try:
        if not kap_adapter or not kap_analyzer:
            raise HTTPException(status_code=400, detail="KAP entegrasyonu aktif değil.")

        summary = valuator.get_portfolio_summary()
        watched_tickers = [
            h.asset_code for h in summary.holdings if h.asset_type.value == "EQUITY"
        ]

        try:
            market_data = market_service.get_full_market_data()
            ipos = market_data.get("ipos", [])
            for ipo in ipos:
                if ipo.get("status") in ("ACTIVE", "UPCOMING", "COMPLETED", "DRAFT"):
                    watched_tickers.append(ipo.get("asset_code"))
        except Exception as e:
            logger.error(f"Could not load IPOs for KAP check: {e}")

        watched_tickers = list(set(watched_tickers))

        if not watched_tickers:
            return {
                "status": "success",
                "message": "Takip edilecek hisse senedi veya IPO bulunamadı.",
                "new_signals": 0,
            }

        raw_disclosures = kap_adapter.fetch_recent_disclosures()
        if not raw_disclosures:
            return {
                "status": "success",
                "message": "Yeni bildirim bulunamadı.",
                "new_signals": 0,
            }

        new_signals = engine.evaluate_kap_disclosures(
            raw_disclosures=raw_disclosures,
            adapter=kap_adapter,
            analyzer=kap_analyzer,
            watched_tickers=watched_tickers,
        )

        if notification_service:
            for disc in new_signals:
                try:
                    notification_service.send_kap_alert(disc)
                except Exception as ne:
                    logger.error(
                        f"KAP alert notification error for disclosure {disc.disclosure_index}: {ne}"
                    )

        return {
            "status": "success",
            "message": f"KAP kontrolü tamamlandı. {len(new_signals)} yeni önemli bildirim bulundu.",
            "new_signals": len(new_signals),
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"KAP Check Error: {e}")
        raise HTTPException(
            status_code=500, detail=f"KAP kontrolü sırasında hata oluştu: {str(e)}"
        )
