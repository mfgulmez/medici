import pytest
from decimal import Decimal
from src.market.adapters.bist_adapter import BISTAdapter

def test_bist_adapter_fetch():
    adapter = BISTAdapter()
    price = adapter.get_stock_price("METEN")
    assert isinstance(price, Decimal)
    assert price >= Decimal('0.0')  # Price can fluctuate below IPO offer price

def test_bist_market_summary():
    from src.market.service import MarketDataService
    from src.market.adapters.tefas_adapter import TEFASAdapter
    from src.market.adapters.tcmb_adapter import TCMBAdapter
    from src.market.adapters.gold_adapter import GoldAdapter
    from src.market.cache import MarketCache

    tcmb = TCMBAdapter()
    market = MarketDataService(
        tefas=TEFASAdapter(),
        tcmb=tcmb,
        gold=GoldAdapter(tcmb_adapter=tcmb),
        cache=MarketCache(),
        bist=BISTAdapter(),
        tracked_funds=['METEN']
    )
    
    summary = market.get_market_summary()
    assert 'BIST 100 (XU100)' in summary
    assert 'METEN' in summary
    assert summary['BIST 100 (XU100)'] > Decimal('0')

