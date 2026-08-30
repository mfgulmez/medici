import os
from datetime import date
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.market.adapters.evds_adapter import EVDSAdapter
from src.persistence.policy_rate_repository import PolicyRateRepository
from src.sync.policy_rate_sync import sync_policy_rate_data


@pytest.fixture
def temp_db(tmp_path):
    db_file = str(tmp_path / "medici.db")
    return db_file


def test_e2e_policy_rate_sync_and_backtest_flow(temp_db):
    # 1. Mock EVDS API response
    mock_client = MagicMock()
    mock_resp = MagicMock()
    mock_resp.status_code = 200
    mock_resp.json.return_value = {
        "items": [
            {"Tarih": "01-01-2023", "TP_KTF17": "9.00"},
            {"Tarih": "23-02-2023", "TP_KTF17": "8.50"},
            {"Tarih": "22-06-2023", "TP_KTF17": "15.00"},
            {"Tarih": "24-08-2023", "TP_KTF17": "25.00"},
            {"Tarih": "21-03-2024", "TP_KTF17": "50.00"},
        ]
    }
    mock_client.get.return_value = mock_resp

    adapter = EVDSAdapter(api_key="test_api_key", client=mock_client)
    repo = PolicyRateRepository(db_path=temp_db)

    # 2. Synchronize
    synced = sync_policy_rate_data(evds_adapter=adapter, repo=repo, force_full=True)
    assert synced == 5
    assert repo.count() == 5
    assert repo.get_latest_rate() == 50.0

    # 3. Data Loader
    data_loader = HistoricalDataLoader(
        cache_dir=str(os.path.dirname(temp_db)),
        tefas=MagicMock(),
        gold=MagicMock(),
        tcmb=MagicMock(),
    )
    data_loader.policy_repo = repo
    data_loader.load_data(date(2023, 1, 1), date(2024, 4, 1), ["TEST_FUND"])

    # Test dynamic lookups
    assert data_loader.get_policy_rate(date(2023, 1, 15)) == 0.09
    assert data_loader.get_policy_rate(date(2023, 7, 1)) == 0.15
    assert data_loader.get_policy_rate(date(2024, 4, 1)) == 0.50

    # 4. Engine with aligned risk free rate
    cfg = BacktestConfig(
        start_date="2023-01-01",
        end_date="2024-04-01",
        initial_capital=100000.0,
        risk_free_rate=0.425,
    )
    engine = BacktestEngine(
        config=cfg,
        data_loader=data_loader,
        signal_engine=MagicMock(),
        allocator=MagicMock(),
        app_config=MagicMock(),
    )
    assert engine is not None
    aligned = data_loader.get_aligned_policy_rates(
        [date(2023, 1, 15), date(2023, 7, 1), date(2024, 4, 1)]
    )
    assert len(aligned) == 3
    assert aligned[0] == 0.09
    assert aligned[1] == 0.15
    assert aligned[2] == 0.50
