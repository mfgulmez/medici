import sqlite3
from datetime import date
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader, PreFlightValidator


def test_preflight_validator_missing_asset(tmp_path):
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    loader = HistoricalDataLoader(
        tefas=mock_tefas,
        gold=mock_gold,
        tcmb=mock_tcmb,
        cache_dir=str(tmp_path),
    )

    with sqlite3.connect(loader.db_path) as conn:
        for i in range(15):
            conn.execute(
                "INSERT INTO historical_prices (asset_code, date, price, volume) VALUES (?, ?, ?, ?)",
                ("AKBNK", f"2023-01-{i + 1:02d}", "15.5", 1000000),
            )

    report = PreFlightValidator.validate_cache(
        data_loader=loader,
        assets=["AKBNK", "KOZAL"],
        start_date=date(2023, 1, 1),
        end_date=date(2023, 1, 30),
        min_required_bars=10,
    )

    assert report.is_valid is False
    assert "KOZAL" in report.missing_assets
    assert report.valid_assets_count == 1
    assert report.total_assets_requested == 2
    assert "KOZAL" in (report.error_message or "")


def test_preflight_validator_all_valid(tmp_path):
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    loader = HistoricalDataLoader(
        tefas=mock_tefas,
        gold=mock_gold,
        tcmb=mock_tcmb,
        cache_dir=str(tmp_path),
    )

    with sqlite3.connect(loader.db_path) as conn:
        for i in range(15):
            conn.execute(
                "INSERT INTO historical_prices (asset_code, date, price, volume) VALUES (?, ?, ?, ?)",
                ("GARAN", f"2023-01-{i + 1:02d}", "25.0", 500000),
            )

    report = PreFlightValidator.validate_cache(
        data_loader=loader,
        assets=["GARAN"],
        start_date=date(2023, 1, 1),
        end_date=date(2023, 1, 30),
        min_required_bars=10,
    )

    assert report.is_valid is True
    assert len(report.missing_assets) == 0
    assert report.valid_assets_count == 1
    assert report.error_message is None
