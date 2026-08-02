from fastapi import APIRouter, HTTPException, Depends
import logging
from decimal import Decimal

from src.dashboard.schemas import MarketResponse
from src.dashboard.deps import get_market_service, get_storage

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get('/market', response_model=MarketResponse)
async def get_market(
    market_service=Depends(get_market_service),
    storage=Depends(get_storage)
):
    """Get high-level market indicators."""
    try:
        usd_try = market_service.get_exchange_rate("USD")
        eur_try = market_service.get_exchange_rate("EUR")
        gold = market_service.get_gold_price()
        policy = market_service.get_policy_rate()
        
        # Determine latest market data update time from portfolio prices
        # (This is an approximation using pending_settlements logic or just now)
        from datetime import datetime, timezone
        last_updated = datetime.now(timezone.utc).isoformat()
        
        return MarketResponse(
            prices={
                "USD/TRY": str(usd_try),
                "EUR/TRY": str(eur_try),
                "XAU/TRY": str(gold)
            },
            policy_rate=str(policy),
            last_updated=last_updated
        )
    except Exception as e:
        logger.error(f'API Error: {e}')
        raise HTTPException(status_code=500, detail='Sunucu hatası oluştu.')

@router.get('/market/all')
async def get_market_all(market_service=Depends(get_market_service)):
    """Fetch full market overview data."""
    try:
        return market_service.get_full_market_data()
    except Exception as e:
        logger.error(f'API Error: {e}')
        raise HTTPException(status_code=500, detail='Sunucu hatası oluştu.')

@router.get('/market/fund_detail')
async def get_fund_detail(code: str, market_service=Depends(get_market_service)):
    try:
        code_upper = code.upper()
        from src.core.taxonomy import TaxonomyRegistry
        taxonomy = TaxonomyRegistry.get(code_upper)
        
        if len(code_upper) == 3:
            data = market_service.get_full_market_data()
            funds = data.get('funds', {})
            if code_upper in funds:
                info = funds[code_upper]
                return {
                    "fund_code": code_upper, 
                    "title": info.get('name', ''), 
                    "price": str(info.get('price', 0)),
                    "buy_valor_days": taxonomy.valor_buy_days,
                    "sell_valor_days": taxonomy.valor_sell_days,
                    "stopaj_rate": float(taxonomy.stopaj_rate)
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
                "stopaj_rate": float(taxonomy.stopaj_rate)
            }
                
        return {"status": "error", "message": "Fon veya Şirket bulunamadı"}
    except Exception as e:
        logger.error(f'API Error: {e}')
        raise HTTPException(status_code=500, detail='Sunucu hatası oluştu.')

@router.get('/market/bist/{symbol}')
async def get_bist_stock_data(symbol: str, market_service=Depends(get_market_service)):
    try:
        price = market_service.get_fund_price(symbol.upper())
        # To get the full details without hasattr, we rely on the implementation or a new service method
        details = {}
        if hasattr(market_service.bist, '_bulk_details_cache'):
            # Temporary duck-typing for backward compatibility until bist adapter is fully refactored
            details = market_service.bist._bulk_details_cache.get(symbol.upper(), {})
        
        return {
            "symbol": symbol.upper(),
            "price": str(price),
            "details": details
        }
    except Exception as e:
        logger.error(f'API Error: {e}')
        raise HTTPException(status_code=500, detail='Sunucu hatası oluştu.')

@router.get('/market/historical')
async def get_historical_price(asset_code: str, date: str, market_service=Depends(get_market_service)):
    """Fetch historical price for a specific asset on a specific date."""
    try:
        from datetime import datetime
        from src.services.market import MarketQueryService
        
        target_date = datetime.strptime(date, "%Y-%m-%d").date()
        query_service = MarketQueryService(market_service)
        price = query_service.get_historical_price(asset_code, target_date)
        
        return {"price": price}
    except Exception as e:
        logger.error(f'API Error: {e}')
        raise HTTPException(status_code=500, detail='Sunucu hatası oluştu.')
