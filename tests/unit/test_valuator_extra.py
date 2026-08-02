import pytest
from unittest.mock import MagicMock
from decimal import Decimal
from src.portfolio.valuator import PortfolioValuator
from src.portfolio.models import HoldingSummary
from src.core.models import AssetType, Holding
from datetime import date

def test_valuator_snapshot_and_inflation_real_execution():
    tracker = MagicMock()
    market = MagicMock()
    storage = MagicMock()
    
    valuator = PortfolioValuator(tracker, market, storage)
    
    holding = Holding(
        asset_code="THYAO",
        asset_type=AssetType.EQUITY,
        quantity=Decimal("100"),
        cost_basis=Decimal("200"),
        purchase_date=date(2025, 1, 1)
    )
    
    tracker.get_holdings.return_value = [holding]
    market.get_stock_price.return_value = Decimal("250")
    market.get_fund_price.return_value = Decimal("250")
    market.get_exchange_rate.return_value = Decimal("35.0")
    storage.get_cash_balance.return_value = Decimal("1000")
    storage.get_pending_cash.return_value = Decimal("500")
    
    # Run get_portfolio_summary directly without mocking to cover valuator logic
    summary = valuator.get_portfolio_summary()
    assert summary.total_value == Decimal("25000") + Decimal("1000") + Decimal("500")
    assert "THYAO" in summary.allocation
    assert summary.cash_balance == Decimal("1000")
    assert summary.pending_cash == Decimal("500")
    
    # Test snapshot conversion
    snap = valuator.get_portfolio_snapshot()
    assert snap.total_value == summary.total_value
    assert snap.holdings["THYAO"] == Decimal("25000")
    
    # Test inflation return
    inf_res = valuator.get_return_vs_inflation(0.10)
    assert "beating_inflation" in inf_res
    
    # Test cache invalidation
    assert valuator._summary_cache is not None
    valuator.invalidate_cache()
    assert valuator._summary_cache is None
