from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import numpy as np
import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.market.adapters.tcmb_adapter import TCMBAdapter
from src.persistence.policy_rate_repository import PolicyRateRepository


@pytest.fixture
def populated_repo(tmp_path):
    db_file = str(tmp_path / "medici_rates.db")
    repo = PolicyRateRepository(db_path=db_file)
    records = [
        {"date": "2023-01-01", "policy_rate": 9.0, "series_code": "TP.KTF17"},
        {"date": "2023-02-23", "policy_rate": 8.5, "series_code": "TP.KTF17"},
        {"date": "2023-06-22", "policy_rate": 15.0, "series_code": "TP.KTF17"},
        {"date": "2023-08-24", "policy_rate": 25.0, "series_code": "TP.KTF17"},
        {"date": "2024-03-21", "policy_rate": 50.0, "series_code": "TP.KTF17"},
    ]
    repo.upsert_batch(records)
    return repo


def test_data_loader_policy_rate_retrieval(populated_repo):
    tefas = MagicMock()
    gold = MagicMock()
    tcmb = MagicMock()
    loader = HistoricalDataLoader(tefas=tefas, gold=gold, tcmb=tcmb)
    loader.policy_repo = populated_repo
    loader.policy_rate_history = [
        (date.fromisoformat(r["date"]), float(r["policy_rate"]) / 100.0)
        for r in populated_repo.get_all_ordered()
    ]

    # Test zero look-ahead rate lookups
    assert loader.get_policy_rate(date(2023, 1, 15)) == 0.09
    assert loader.get_policy_rate(date(2023, 2, 23)) == 0.085
    assert loader.get_policy_rate(date(2023, 5, 1)) == 0.085
    assert loader.get_policy_rate(date(2023, 6, 22)) == 0.15
    assert loader.get_policy_rate(date(2023, 9, 1)) == 0.25
    assert loader.get_policy_rate(date(2024, 3, 21)) == 0.50
    assert loader.get_policy_rate(date(2024, 8, 1)) == 0.50

    # Look-ahead bias guard test
    loader.simulation_end_date = date(2023, 6, 1)
    # Date beyond simulation_end_date should clamp/respect simulation_end_date
    assert loader.get_policy_rate(date(2023, 7, 1)) == 0.085


def test_data_loader_get_aligned_policy_rates(populated_repo):
    tefas = MagicMock()
    gold = MagicMock()
    tcmb = MagicMock()
    loader = HistoricalDataLoader(tefas=tefas, gold=gold, tcmb=tcmb)
    loader.policy_repo = populated_repo
    loader.policy_rate_history = [
        (date.fromisoformat(r["date"]), float(r["policy_rate"]) / 100.0)
        for r in populated_repo.get_all_ordered()
    ]

    dates = [
        date(2023, 1, 10),
        date(2023, 3, 1),
        date(2023, 7, 1),
        date(2024, 4, 1),
    ]

    rates_arr = loader.get_aligned_policy_rates(dates)
    assert isinstance(rates_arr, np.ndarray)
    assert len(rates_arr) == 4
    np.testing.assert_allclose(rates_arr, [0.09, 0.085, 0.15, 0.50])


def test_tcmb_adapter_dynamic_policy_rate(monkeypatch):
    adapter = TCMBAdapter()
    mock_repo = MagicMock()
    mock_repo.get_latest_rate.return_value = 53.15

    monkeypatch.setattr(
        "src.persistence.policy_rate_repository.PolicyRateRepository.get_latest_rate",
        mock_repo.get_latest_rate,
    )

    rate = adapter.get_policy_rate()
    assert rate == Decimal("53.15")
