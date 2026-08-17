import os
import shutil
import tempfile
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import PricePoint
from src.market.cache import MarketCache
from src.market.historical_cache import HistoricalPriceRepository
from src.services.market import MarketQueryService


@pytest.fixture
def temp_repo():
    temp_dir = tempfile.mkdtemp()
    db_path = os.path.join(temp_dir, "test_hist.db")
    repo = HistoricalPriceRepository(db_path=db_path)
    yield repo
    shutil.rmtree(temp_dir, ignore_errors=True)


@pytest.fixture
def mock_market_port():
    port = MagicMock()
    port.cache = MarketCache()
    port.storage = None
    port.gold = MagicMock()
    port.tcmb = MagicMock()
    port.tefas = MagicMock()
    port.bist = MagicMock()
    port.ipo = MagicMock()
    return port


def test_historical_cache_repository_crud(temp_repo):
    p1 = PricePoint(date=date(2026, 1, 1), price=Decimal("100.50"))
    p2 = PricePoint(date=date(2026, 1, 2), price=Decimal("102.75"))

    temp_repo.save_prices("TEST_FUND", [p1, p2])

    res = temp_repo.get_prices("TEST_FUND", date(2026, 1, 1), date(2026, 1, 2))
    assert len(res) == 2
    assert res[0].price == Decimal("100.50")
    assert res[1].price == Decimal("102.75")

    # Range out of bounds
    res_empty = temp_repo.get_prices("TEST_FUND", date(2026, 2, 1), date(2026, 2, 2))
    assert len(res_empty) == 0


def test_market_query_service_l2_cache_hit(temp_repo, mock_market_port):
    p1 = PricePoint(date=date(2026, 1, 1), price=Decimal("50.00"))
    temp_repo.save_prices("TI1", [p1])

    service = MarketQueryService(mock_market_port, historical_cache=temp_repo)
    res = service.get_historical_price_range("TI1", date(2026, 1, 1), date(2026, 1, 1))

    assert len(res) == 1
    assert res[0]["price"] == "50.00"
    # Verify adapter was not called
    mock_market_port.tefas.get_fund_history.assert_not_called()


def test_market_query_service_smart_catalog_routing(temp_repo, mock_market_port):
    # Seed tefas_all_funds catalog with TIE as YAT
    mock_market_port.cache.set(
        "tefas_all_funds", {"TIE": {"price": 10.0, "kind": "YAT"}}
    )
    mock_market_port.tefas.get_fund_history.return_value = [
        PricePoint(date=date(2024, 1, 1), price=Decimal("15.00"))
    ]

    service = MarketQueryService(mock_market_port, historical_cache=temp_repo)
    res = service.get_historical_price_range("TIE", date(2024, 1, 1), date(2024, 1, 1))

    assert len(res) == 1
    assert res[0]["price"] == "15.00"
    mock_market_port.tefas.get_fund_history.assert_called_once_with(
        "TIE", date(2024, 1, 1), date(2024, 1, 1), kind="YAT"
    )


def test_market_query_service_gold_and_currency(temp_repo, mock_market_port):
    mock_market_port.gold.get_gold_history.return_value = [
        PricePoint(date=date(2024, 1, 1), price=Decimal("3000.00"))
    ]
    mock_market_port.tcmb.get_exchange_rate_history.return_value = [
        PricePoint(date=date(2024, 1, 1), price=Decimal("34.50"))
    ]

    service = MarketQueryService(mock_market_port, historical_cache=temp_repo)

    gold_res = service.get_historical_price_range(
        "GLD", date(2024, 1, 1), date(2024, 1, 1)
    )
    assert gold_res[0]["price"] == "3000.00"

    usd_res = service.get_historical_price_range(
        "USD", date(2024, 1, 1), date(2024, 1, 1)
    )
    assert usd_res[0]["price"] == "34.50"
