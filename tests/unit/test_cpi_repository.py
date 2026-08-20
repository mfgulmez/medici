from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.persistence.cpi_repository import CPIHistoryRepository


def test_cpi_repository_crud(tmp_path):
    db_path = str(tmp_path / "test_cpi.db")
    # Initialize schema with migrations
    _adapter = SQLiteAdapter(db_path)

    repo = CPIHistoryRepository(db_path=db_path)

    records = [
        {
            "year_month": "2024-01",
            "cpi_index": 1850.45,
            "yoy_rate": 0.6486,
            "mom_rate": 0.0453,
            "release_date": "2024-02-03",
        },
        {
            "year_month": "2024-02",
            "cpi_index": 1934.20,
            "yoy_rate": 0.6707,
            "mom_rate": 0.0453,
            "release_date": "2024-03-03",
        },
    ]

    inserted = repo.upsert_batch(records)
    assert inserted == 2
    assert repo.count() == 2

    # Query range
    range_res = repo.get_cpi_range("2024-01", "2024-02")
    assert len(range_res) == 2
    assert range_res[0]["year_month"] == "2024-01"

    # Query latest published (look-ahead bias check)
    # On 2024-02-15, only 2024-01 (released 2024-02-03) should be published
    latest = repo.get_latest_published("2024-02-15")
    assert latest is not None
    assert latest["year_month"] == "2024-01"

    # On 2024-03-05, 2024-02 (released 2024-03-03) is published
    latest_march = repo.get_latest_published("2024-03-05")
    assert latest_march is not None
    assert latest_march["year_month"] == "2024-02"

    # On 2024-01-15, nothing from 2024 was published yet
    latest_before = repo.get_latest_published("2024-01-15")
    assert latest_before is None
