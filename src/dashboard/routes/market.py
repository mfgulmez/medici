import logging
import typing
from datetime import UTC

from fastapi import APIRouter, Depends, HTTPException

from src.dashboard.deps import (
    get_market_query_service,
    get_market_service,
    get_storage,
)
from src.dashboard.schemas import (
    FundDetailResponse,
    HistoricalPriceResponse,
    MarketResponse,
    MarketSearchItemResponse,
    MarketUniverseResponse,
)

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get("/market", response_model=MarketResponse)
async def get_market(
    market_service: typing.Any = Depends(get_market_service),
    storage: typing.Any = Depends(get_storage),
) -> typing.Any:
    """Get high-level market indicators."""
    try:
        usd_try = market_service.get_exchange_rate("USD")
        eur_try = market_service.get_exchange_rate("EUR")
        gold = market_service.get_gold_price()
        policy = market_service.get_policy_rate()

        # Determine latest market data update time from portfolio prices
        # (This is an approximation using pending_settlements logic or just now)
        from datetime import datetime

        last_updated = datetime.now(UTC).isoformat()

        return MarketResponse(
            prices={
                "USD/TRY": str(usd_try),
                "EUR/TRY": str(eur_try),
                "XAU/TRY": str(gold),
            },
            policy_rate=str(policy),
            last_updated=last_updated,
        )
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/market/all")
async def get_market_all(
    market_service: typing.Any = Depends(get_market_service),
) -> typing.Any:
    """Fetch full market overview data."""
    try:
        return market_service.get_full_market_data()
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


async def _fetch_fund_detail(code: str, market_service: typing.Any) -> typing.Any:
    try:
        code_upper = code.upper()
        from src.core.taxonomy import TaxonomyRegistry

        taxonomy = TaxonomyRegistry.get(code_upper)

        if len(code_upper) == 3:
            data = market_service.get_full_market_data()
            funds = data.get("funds", {})
            if code_upper in funds:
                info = funds[code_upper]
                return {
                    "fund_code": code_upper,
                    "title": info.get("name", ""),
                    "price": str(info.get("price", 0)),
                    "buy_valor_days": taxonomy.valor_buy_days,
                    "sell_valor_days": taxonomy.valor_sell_days,
                    "stopaj_rate": float(taxonomy.stopaj_rate),
                }

        price = market_service.get_fund_price(code_upper)
        if price == 0:
            price = market_service.get_stock_price(code_upper)

        if price > 0:
            return {
                "fund_code": code_upper,
                "title": "",
                "price": str(price),
                "buy_valor_days": taxonomy.valor_buy_days,
                "sell_valor_days": taxonomy.valor_sell_days,
                "stopaj_rate": float(taxonomy.stopaj_rate),
            }

        raise HTTPException(status_code=404, detail="Fon veya Şirket bulunamadı")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/market/funds/{code}", response_model=FundDetailResponse)
@router.get("/market/fund/{code}", response_model=FundDetailResponse)
async def get_fund_detail_by_path(
    code: str, market_service: typing.Any = Depends(get_market_service)
) -> typing.Any:
    """Fetch fund or stock detail specifications by ticker code path parameter."""
    return await _fetch_fund_detail(code, market_service)


@router.get("/market/fund_detail", response_model=FundDetailResponse)
async def get_fund_detail(
    code: str, market_service: typing.Any = Depends(get_market_service)
) -> typing.Any:
    """Fetch fund or stock detail specifications by ticker code query parameter."""
    return await _fetch_fund_detail(code, market_service)


@router.get("/market/bist/{symbol}")
async def get_bist_stock_data(
    symbol: str, market_service: typing.Any = Depends(get_market_service)
) -> typing.Any:
    """Get BIST stock details by symbol."""
    try:
        price = market_service.get_stock_price(symbol.upper())
        details = {}
        if hasattr(market_service, "get_stock_details"):
            details = market_service.get_stock_details(symbol.upper())
        elif hasattr(market_service, "bist") and hasattr(
            market_service.bist, "get_stock_details"
        ):
            details = market_service.bist.get_stock_details(symbol.upper())

        return {"symbol": symbol.upper(), "price": str(price), "details": details}
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/market/historical", response_model=HistoricalPriceResponse)
async def get_historical_price(
    asset_code: str,
    date: str,
    query_service: typing.Any = Depends(get_market_query_service),
) -> typing.Any:
    """Fetch historical price range for a specific asset from the given date to today."""
    from datetime import date as dt_date
    from datetime import datetime

    try:
        start_date = datetime.strptime(date, "%Y-%m-%d").date()
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail="Geçersiz tarih formatı. YYYY-MM-DD formatında olmalıdır.",
        )

    try:
        end_date = dt_date.today()
        history = query_service.get_historical_price_range(
            asset_code, start_date, end_date
        )

        if history:
            return {"data": history}

        # Fallback to single price
        price = query_service.get_historical_price(asset_code, start_date)
        return {"data": [{"date": start_date.isoformat(), "price": price}]}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"API Error: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get("/market/search", response_model=list[MarketSearchItemResponse])
async def search_market(
    q: str = "", market_service: typing.Any = Depends(get_market_service)
) -> typing.Any:
    """Search all available market assets by symbol or name."""
    try:
        query = q.lower().strip()
        data = market_service.get_full_market_data()

        results = []

        # 1. BIST Equities
        for sym, info in data.get("bist", {}).items():
            name = info.get("name", "")
            if not query or query in sym.lower() or query in name.lower():
                results.append(
                    {"value": sym, "label": f"{sym} - {name}", "type": "BIST Equity"}
                )

        # 2. TEFAS Funds
        for code, info in data.get("funds", {}).items():
            name = info.get("name", "")
            if not query or query in code.lower() or query in name.lower():
                results.append(
                    {"value": code, "label": f"{code} - {name}", "type": "TEFAS Fund"}
                )

        # 3. Currencies (TCMB)
        for code in data.get("currencies", {}).keys():
            if not query or query in code.lower() or query in "currency fx döviz":
                results.append(
                    {
                        "value": code,
                        "label": f"{code} - Exchange Rate",
                        "type": "Currency",
                    }
                )

        # 4. Gold
        if not query or query in "gld xau gold altın":
            results.append(
                {"value": "GLD", "label": "GLD - Gram Gold (TRY)", "type": "Commodity"}
            )

        # Return top 50 matches
        return results[:50]
    except Exception as e:
        logger.error(f"API Error in search: {e}")
        raise HTTPException(status_code=500, detail="Sunucu hatası oluştu.")


@router.get(
    "/market/universes",
    response_model=list[MarketSearchItemResponse | MarketUniverseResponse | typing.Any],
)
async def list_market_universes() -> typing.Any:
    """Retrieve pre-curated market universe baskets (BIST-30, TEFAS categories, Defensive)."""
    from src.market.universes import MarketUniverseProvider

    return [
        {
            "id": u.id,
            "name": u.name,
            "category": u.category,
            "description": u.description,
            "asset_count": u.asset_count,
            "assets": u.assets,
            "default_rebalance_frequency": u.default_rebalance_frequency,
        }
        for u in MarketUniverseProvider.get_all_universes()
    ]


@router.get("/market/taxonomy-presets")
async def list_taxonomy_presets() -> typing.Any:
    """Retrieve industry-standard, plateau-calibrated strategy presets by asset taxonomy."""
    from src.market.universes import MarketUniverseProvider

    return [
        {
            "taxonomy": p.taxonomy.value,
            "name": p.name,
            "description": p.description,
            "rsi_oversold": p.rsi_oversold,
            "dip_buy_atr_multiplier": p.dip_buy_atr_multiplier,
            "profit_take_atr_multiplier": p.profit_take_atr_multiplier,
            "profit_take_ratio": p.profit_take_ratio,
            "trailing_stop_atr_multiplier": p.trailing_stop_atr_multiplier,
            "sma_short": p.sma_short,
            "sma_long": p.sma_long,
            "cooldown_days": p.cooldown_days,
            "execution_model": p.execution_model,
            "settlement_lag_days": p.settlement_lag_days,
        }
        for p in MarketUniverseProvider.get_taxonomy_presets()
    ]
