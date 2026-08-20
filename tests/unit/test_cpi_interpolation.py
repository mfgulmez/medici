from datetime import date
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader


def test_cpi_daily_linear_interpolation(tmp_path):
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    loader = HistoricalDataLoader(
        tefas=mock_tefas,
        gold=mock_gold,
        tcmb=mock_tcmb,
        cache_dir=str(tmp_path),
    )

    # Set synthetic monthly CPI records
    loader.cpi_history = [
        {"year_month": "2024-01", "cpi_index": 1000.0, "release_date": "2024-02-03"},
        {"year_month": "2024-02", "cpi_index": 1100.0, "release_date": "2024-03-03"},
    ]

    # Day 1 of Jan: progress 0 -> index = 1000.0
    cpi_jan1 = loader.get_cpi_index(date(2024, 1, 1))
    assert cpi_jan1 == 1000.0

    # Mid Jan (e.g. Jan 16): (16-1)/31 ≈ 0.48387 -> 1000 + 0.48387 * 100 ≈ 1048.38
    cpi_jan16 = loader.get_cpi_index(date(2024, 1, 16))
    assert cpi_jan16 is not None
    assert 1045.0 < cpi_jan16 < 1055.0

    # Day 1 of Feb: progress 0 -> index = 1100.0
    cpi_feb1 = loader.get_cpi_index(date(2024, 2, 1))
    assert cpi_feb1 == 1100.0


def test_cpi_index_empty_history(tmp_path):
    loader = HistoricalDataLoader(
        tefas=MagicMock(),
        gold=MagicMock(),
        tcmb=MagicMock(),
        cache_dir=str(tmp_path),
    )
    loader.cpi_history = []

    assert loader.get_cpi_index(date(2024, 1, 1)) is None
