from datetime import date, datetime
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.core.models import PricePoint
from src.services.market import MarketQueryService


def test_market_query_service_gold():
    mock_port = MagicMock()
    mock_port.gold.get_gold_price.return_value = Decimal("3100.50")
    service = MarketQueryService(mock_port)

    price = service.get_historical_price("GLD", date(2026, 1, 1))
    assert price == "3100.50"


def test_market_query_service_tefas():
    mock_port = MagicMock()
    mock_port.tefas.get_fund_price.return_value = Decimal("10.25")
    service = MarketQueryService(mock_port)

    price = service.get_historical_price("TIE", date(2026, 1, 1))
    assert price == "10.25"


def test_market_query_service_tcmb_fallback():
    mock_port = MagicMock()
    mock_port.tefas.get_fund_price.side_effect = Exception("TEFAS error")
    mock_port.get_fund_price.side_effect = Exception("Service error")
    mock_port.get_exchange_rate.return_value = Decimal("35.00")
    service = MarketQueryService(mock_port)

    price = service.get_historical_price("USD", date(2026, 1, 1))
    assert price == "35.00"


def test_market_query_service_ipo_and_bist():
    mock_port = MagicMock()
    mock_port.tefas.get_fund_price.return_value = Decimal("0")
    mock_port.get_fund_price.return_value = Decimal("0")
    mock_port.get_exchange_rate.return_value = Decimal("0")
    mock_port.ipo.get_ipo_price.return_value = Decimal("25.00")

    service = MarketQueryService(mock_port)
    price = service.get_historical_price("NEWIPO", date(2026, 1, 1))
    assert price == "25.00"


def test_market_query_service_bist_history():
    mock_port = MagicMock()
    mock_port.tefas.get_fund_price.return_value = Decimal("0")
    mock_port.get_fund_price.return_value = Decimal("0")
    mock_port.get_exchange_rate.return_value = Decimal("0")
    mock_port.ipo = None

    mock_bist = MagicMock()
    mock_bist.get_stock_history.return_value = [
        PricePoint(date=date(2026, 1, 1), price=Decimal("150.00"))
    ]
    mock_port.bist = mock_bist

    service = MarketQueryService(mock_port)
    price = service.get_historical_price("THYAO", date(2026, 1, 1))
    assert price == "150.00"


def test_get_historical_price_range_db_snapshots():
    mock_port = MagicMock()
    mock_storage = MagicMock()
    mock_snap = MagicMock()
    mock_snap.timestamp = datetime(2026, 1, 1)
    mock_snap.price = Decimal("100.00")
    mock_storage.get_price_history.return_value = [mock_snap]
    mock_port.storage = mock_storage

    service = MarketQueryService(mock_port)
    res = service.get_historical_price_range("THYAO", date(2026, 1, 1), date(2026, 1, 2))
    assert len(res) == 1
    assert res[0]["price"] == "100.00"


def test_get_historical_price_range_tefas():
    mock_port = MagicMock()
    mock_port.storage = None
    mock_port.tefas.get_fund_history.return_value = [
        PricePoint(date=date(2024, 1, 1), price=Decimal("15.50"))
    ]

    service = MarketQueryService(mock_port)
    res = service.get_historical_price_range("MAC", date(2026, 1, 1), date(2026, 1, 2))
    assert len(res) == 1
    assert res[0]["price"] == "15.50"


def test_get_historical_price_range_ipo_fallback():
    mock_port = MagicMock()
    mock_port.storage = None
    mock_port.tefas.get_fund_history.return_value = []
    mock_port.bist = None
    mock_port.get_active_ipos.return_value = [{"asset_code": "TEST", "price": "50.0"}]

    service = MarketQueryService(mock_port)
    res = service.get_historical_price_range("TEST", date(2026, 1, 1), date(2026, 1, 2))
    assert len(res) == 2
    assert res[0]["price"] == "50.0"
