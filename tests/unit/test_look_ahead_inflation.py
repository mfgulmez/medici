from datetime import date
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader


def test_get_latest_published_cpi_prevents_lookahead(tmp_path):
    loader = HistoricalDataLoader(
        tefas=MagicMock(),
        gold=MagicMock(),
        tcmb=MagicMock(),
        cache_dir=str(tmp_path),
    )

    loader.cpi_history = [
        {"year_month": "2024-01", "cpi_index": 1000.0, "release_date": "2024-02-03"},
        {"year_month": "2024-02", "cpi_index": 1050.0, "release_date": "2024-03-03"},
        {"year_month": "2024-03", "cpi_index": 1080.0, "release_date": "2024-04-03"},
    ]

    # 1. On Jan 20, 2024 (before Jan CPI was released on Feb 3): no 2024 data should be visible
    res_jan20 = loader.get_latest_published_cpi(date(2024, 1, 20))
    assert res_jan20 is None

    # 2. On Feb 10, 2024 (after Jan release on Feb 3, before Feb release on Mar 3):
    # Only Jan data should be returned
    res_feb10 = loader.get_latest_published_cpi(date(2024, 2, 10))
    assert res_feb10 is not None
    assert res_feb10["year_month"] == "2024-01"
    assert res_feb10["cpi_index"] == 1000.0

    # 3. On Mar 4, 2024 (after Feb release on Mar 3):
    # Feb data should be returned
    res_mar4 = loader.get_latest_published_cpi(date(2024, 3, 4))
    assert res_mar4 is not None
    assert res_mar4["year_month"] == "2024-02"
    assert res_mar4["cpi_index"] == 1050.0
