import os

import pytest

from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def db_adapter(tmp_path):
    """Provides a fresh SQLiteAdapter instance backed by a temporary file database."""
    db_path = os.path.join(tmp_path, "test_medici_integration.db")
    adapter = SQLiteAdapter(db_path)
    yield adapter
    adapter.close()
