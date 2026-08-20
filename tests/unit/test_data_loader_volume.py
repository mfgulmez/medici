from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.core.models import PricePoint


def test_data_loader_stores_and_returns_volume(tmp_path):
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()
    mock_bist = MagicMock()

    mock_bist.get_stock_history.return_value = [
        PricePoint(
            date=date(2026, 1, 1),
            price=Decimal("100.00"),
            volume=5000000,
        ),
        PricePoint(
            date=date(2026, 1, 2),
            price=Decimal("102.00"),
            volume=6200000,
        ),
    ]

    loader = HistoricalDataLoader(
        tefas=mock_tefas,
        gold=mock_gold,
        tcmb=mock_tcmb,
        bist=mock_bist,
        cache_dir=str(tmp_path),
    )

    loader.load_data(date(2026, 1, 1), date(2026, 1, 2), ["THYAO"])

    # Query equity volume
    assert loader.get_volume("THYAO", date(2026, 1, 1)) == 5000000.0
    assert loader.get_volume("THYAO", date(2026, 1, 2)) == 6200000.0

    # Query nonexistent asset / TEFAS fund fallback
    assert loader.get_volume("TIE", date(2026, 1, 1)) == 1000000.0


def test_data_loader_forward_fills_volume(tmp_path):
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()
    mock_bist = MagicMock()

    mock_bist.get_stock_history.return_value = [
        PricePoint(
            date=date(2026, 1, 2),  # Friday
            price=Decimal("100.00"),
            volume=4500000,
        ),
    ]

    loader = HistoricalDataLoader(
        tefas=mock_tefas,
        gold=mock_gold,
        tcmb=mock_tcmb,
        bist=mock_bist,
        cache_dir=str(tmp_path),
    )

    # Load across weekend
    loader.load_data(date(2026, 1, 2), date(2026, 1, 4), ["THYAO"])

    # Saturday should forward fill Friday's volume
    assert loader.get_volume("THYAO", date(2026, 1, 3)) == 4500000.0
