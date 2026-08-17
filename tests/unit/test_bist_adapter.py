from decimal import Decimal
from unittest.mock import patch

from src.market.adapters.bist_adapter import BISTAdapter


@patch("src.market.adapters.bist_adapter.BISTAdapter.get_stock_price")
def test_bist_adapter_fetch(mock_get_price):
    mock_get_price.return_value = Decimal("150.5")
    adapter = BISTAdapter()
    price = adapter.get_stock_price("METEN")
    assert isinstance(price, Decimal)
    assert price >= Decimal("0.0")


@patch("src.market.adapters.tcmb_adapter.TCMBAdapter.get_exchange_rate")
@patch("src.market.adapters.tcmb_adapter.TCMBAdapter.get_policy_rate")
@patch("src.market.adapters.gold_adapter.GoldAdapter.get_gold_price")
@patch("src.market.adapters.bist_adapter.BISTAdapter.get_stock_price")
@patch("src.market.adapters.tefas_adapter.TEFASAdapter.get_fund_price")
def test_bist_market_summary(
    mock_tefas, mock_bist_price, mock_gold, mock_tcmb_policy, mock_tcmb
):
    from src.market.adapters.gold_adapter import GoldAdapter
    from src.market.adapters.tcmb_adapter import TCMBAdapter
    from src.market.adapters.tefas_adapter import TEFASAdapter
    from src.market.cache import MarketCache
    from src.market.service import MarketDataService

    mock_bist_price.return_value = Decimal("10000.0")
    mock_tcmb.return_value = Decimal("34.0")
    mock_tcmb_policy.return_value = Decimal("50.0")
    mock_gold.return_value = Decimal("2500.0")
    mock_tefas.return_value = Decimal("2.0")

    tcmb = TCMBAdapter()
    bist = BISTAdapter()
    market = MarketDataService(
        tefas=TEFASAdapter(),
        tcmb=tcmb,
        gold=GoldAdapter(tcmb_adapter=tcmb),
        cache=MarketCache(),
        bist=bist,
        tracked_funds=["METEN"],
    )

    summary = market.get_market_summary()

    assert "BIST 100 (XU100)" in summary
    assert "METEN" in summary
    assert summary["BIST 100 (XU100)"] > Decimal("0")
