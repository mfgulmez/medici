import pytest

from src.persistence.policy_rate_repository import PolicyRateRepository


@pytest.fixture
def temp_db(tmp_path):
    db_file = str(tmp_path / "test_medici.db")
    return db_file


def test_policy_rate_repo_init_and_upsert(temp_db):
    repo = PolicyRateRepository(db_path=temp_db)
    assert repo.count() == 0

    records = [
        {"date": "2023-01-01", "policy_rate": 9.0, "series_code": "TP.KTF17"},
        {"date": "2023-02-23", "policy_rate": 8.5, "series_code": "TP.KTF17"},
        {"date": "2024-03-21", "policy_rate": 50.0, "series_code": "TP.KTF17"},
    ]

    inserted = repo.upsert_batch(records)
    assert inserted == 3
    assert repo.count() == 3

    # Idempotent upsert with rate update
    records_update = [
        {"date": "2024-03-21", "policy_rate": 50.5, "series_code": "TP.KTF17"},
    ]
    repo.upsert_batch(records_update)
    assert repo.count() == 3
    assert repo.get_rate_for_date("2024-03-21") == 50.5


def test_policy_rate_repo_zero_look_ahead(temp_db):
    repo = PolicyRateRepository(db_path=temp_db)
    records = [
        {"date": "2023-01-01", "policy_rate": 9.0, "series_code": "TP.KTF17"},
        {"date": "2023-06-22", "policy_rate": 15.0, "series_code": "TP.KTF17"},
        {"date": "2024-03-21", "policy_rate": 50.0, "series_code": "TP.KTF17"},
    ]
    repo.upsert_batch(records)

    # Before any record
    assert repo.get_rate_for_date("2022-12-31") is None

    # Exact date matches
    assert repo.get_rate_for_date("2023-01-01") == 9.0
    assert repo.get_rate_for_date("2023-06-21") == 9.0
    assert repo.get_rate_for_date("2023-06-22") == 15.0
    assert repo.get_rate_for_date("2024-01-01") == 15.0
    assert repo.get_rate_for_date("2024-03-21") == 50.0
    assert repo.get_rate_for_date("2025-01-01") == 50.0


def test_policy_rate_repo_get_latest_and_series(temp_db):
    repo = PolicyRateRepository(db_path=temp_db)
    records = [
        {"date": "2023-01-01", "policy_rate": 9.0, "series_code": "TP.KTF17"},
        {"date": "2023-06-22", "policy_rate": 15.0, "series_code": "TP.KTF17"},
        {"date": "2024-03-21", "policy_rate": 50.0, "series_code": "TP.KTF17"},
    ]
    repo.upsert_batch(records)

    assert repo.get_latest_rate() == 50.0

    series = repo.get_rate_series("2023-01-01", "2023-12-31")
    assert len(series) == 2
    assert series["2023-01-01"] == 9.0
    assert series["2023-06-22"] == 15.0
