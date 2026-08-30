from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.market.cache import MarketCache
from src.market.service import MarketDataService


@pytest.fixture
def mock_adapters():
    tefas = MagicMock()
    tcmb = MagicMock()
    gold = MagicMock()
    ipo = MagicMock()
    bist = MagicMock()
    cache = MarketCache()
    return tefas, tcmb, gold, ipo, bist, cache


def test_get_all_prices(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tefas.get_fund_price.return_value = Decimal("15.50")
    tcmb.get_exchange_rate.return_value = Decimal("34.20")
    gold.get_gold_price.return_value = Decimal("3050.00")

    service = MarketDataService(
        tefas, tcmb, gold, cache, ipo=ipo, bist=bist, tracked_funds=["TIE"]
    )

    prices = service.get_all_prices()
    assert prices["TIE"] == Decimal("15.50")
    assert prices["USD"] == Decimal("34.20")
    assert prices["GOLD"] == Decimal("3050.00")


def test_get_fund_price_cached(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    cache.set("fund_TIE_latest", Decimal("20.00"))
    service = MarketDataService(tefas, tcmb, gold, cache, bist=bist)

    price = service.get_fund_price("TIE")
    assert price == Decimal("20.00")
    tefas.get_fund_price.assert_not_called()


def test_get_fund_price_bulk_cache(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    cache.set("tefas_all_funds", {"TIE": {"price": 25.50, "name": "TIE Fund"}})
    service = MarketDataService(tefas, tcmb, gold, cache, bist=bist)

    price = service.get_fund_price("TIE")
    assert price == Decimal("25.50")
    assert cache.get("fund_TIE_latest") == Decimal("25.50")
    tefas.get_fund_price.assert_not_called()


def test_get_fund_price_tefas_fetch(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tefas.get_fund_price.return_value = Decimal("30.00")
    service = MarketDataService(tefas, tcmb, gold, cache, bist=bist)

    price = service.get_fund_price("TIE")
    assert price == Decimal("30.00")
    assert cache.get("fund_TIE_latest") == Decimal("30.00")


def test_get_fund_price_ipo_fallback(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tefas.get_fund_price.side_effect = Exception("TEFAS error")
    ipo.get_ipo_price.return_value = Decimal("50.00")

    service = MarketDataService(tefas, tcmb, gold, cache, ipo=ipo, bist=bist)

    price = service.get_fund_price("IPOFUND")
    assert price == Decimal("50.00")


def test_get_fund_price_failure_returns_zero(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tefas.get_fund_price.side_effect = Exception("Down")
    ipo.get_ipo_price.side_effect = Exception("No IPO")
    service = MarketDataService(tefas, tcmb, gold, cache, ipo=ipo, bist=bist)

    price = service.get_fund_price("INVALID")
    assert price == Decimal("0")


def test_get_fund_history(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tefas.get_fund_history.return_value = [{"date": "2026-01-01", "price": 10.0}]
    service = MarketDataService(tefas, tcmb, gold, cache, bist=bist)

    assert len(service.get_fund_history("TIE", "2026-01-01", "2026-01-02")) == 1
    assert len(service.get_fund_history("INVALID_LEN", "2026-01-01", "2026-01-02")) == 0


def test_get_exchange_rate_and_gold(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tcmb.get_exchange_rate.return_value = Decimal("35.00")
    gold.get_gold_price.return_value = Decimal("3100.00")
    tcmb.get_policy_rate.return_value = Decimal("50.0")

    service = MarketDataService(tefas, tcmb, gold, cache, bist=bist)

    assert service.get_exchange_rate("USD") == Decimal("35.00")
    assert service.get_exchange_rate("USD") == Decimal(
        "35.00"
    )  # Second call from cache
    assert tcmb.get_exchange_rate.call_count == 1

    assert service.get_gold_price() == Decimal("3100.00")
    assert service.get_gold_price() == Decimal("3100.00")  # Cache
    assert gold.get_gold_price.call_count == 1

    assert service.get_policy_rate() == Decimal("50.0")
    assert service.get_policy_rate() == Decimal("50.0")  # Cache
    assert tcmb.get_policy_rate.call_count == 1


def test_get_active_ipos(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    ipo.get_active_ipos.return_value = [{"code": "TEST", "name": "Test IPO"}]
    service = MarketDataService(tefas, tcmb, gold, cache, ipo=ipo, bist=bist)

    res = service.get_active_ipos()
    assert len(res) == 1
    assert service.get_active_ipos() == res  # Cache
    assert ipo.get_active_ipos.call_count == 1

    service_no_ipo = MarketDataService(tefas, tcmb, gold, cache, ipo=None, bist=bist)
    assert service_no_ipo.get_active_ipos() == []


def test_warm_up_cache(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tcmb.get_all_exchange_rates.return_value = {
        "USD": Decimal("34.0"),
        "EUR": Decimal("37.0"),
    }
    tefas.get_all_fund_prices.return_value = {
        "TIE": {"price": Decimal("15.0"), "name": "TIE Fund"}
    }
    gold.get_gold_price.return_value = Decimal("3000.0")
    ipo.get_active_ipos.return_value = [{"code": "IPO1"}]
    tcmb.get_policy_rate.return_value = Decimal("50.0")

    service = MarketDataService(tefas, tcmb, gold, cache, ipo=ipo, bist=bist)
    service.warm_up_cache()

    assert cache.get("fx_USD") == Decimal("34.0")
    assert cache.get("fund_TIE_latest") == Decimal("15.0")
    assert cache.get("gold_price") == Decimal("3000.0")
    assert cache.get("policy_rate") == Decimal("50.0")


def test_get_market_summary_and_full_data(mock_adapters):
    tefas, tcmb, gold, ipo, bist, cache = mock_adapters
    tcmb.get_exchange_rate.return_value = Decimal("34.0")
    gold.get_gold_price.return_value = Decimal("3000.0")
    tcmb.get_policy_rate.return_value = Decimal("50.0")
    tefas.get_fund_price.return_value = Decimal("10.0")
    bist.get_stock_price.return_value = Decimal("10000.0")

    service = MarketDataService(
        tefas, tcmb, gold, cache, ipo=ipo, bist=bist, tracked_funds=["TIE"]
    )
    summary = service.get_market_summary()
    assert summary["USD/TRY"] == Decimal("34.0")
    assert summary["TIE"] == Decimal("10.0")

    tcmb.get_all_exchange_rates.return_value = {"USD": Decimal("34.0")}
    tefas.get_all_fund_prices.return_value = {"TIE": {"price": Decimal("10.0")}}
    ipo.get_active_ipos.return_value = []

    full = service.get_full_market_data()
    assert full["policy_rate"] == Decimal("50.0")
    assert "USD" in full["currencies"]
    assert "TIE" in full["funds"]
