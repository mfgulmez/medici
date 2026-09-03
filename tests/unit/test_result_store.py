"""
Tests for BacktestResultStore — JSON-based persistent storage.
"""

import json
import os
from datetime import date
from decimal import Decimal

import pytest

from src.backtest.models import (
    BacktestConfig,
    BacktestResult,
    DailySnapshot,
    OptimizationResult,
)
from src.backtest.result_store import BacktestResultStore, OptimizerResultStore


def _make_result(
    sharpe: float = 1.5,
    total_return: float = 25.0,
    max_dd: float = 10.0,
    start: str = "2025-01-01",
    end: str = "2025-06-30",
    capital: float = 100000.0,
) -> BacktestResult:
    """Create a minimal BacktestResult for testing."""
    cfg = BacktestConfig(
        start_date=date.fromisoformat(start),
        end_date=date.fromisoformat(end),
        initial_capital=Decimal(str(capital)),
    )
    return BacktestResult(
        config=cfg,
        final_value=Decimal(str(capital * (1 + total_return / 100))),
        total_return_pct=total_return,
        max_drawdown_pct=max_dd,
        sharpe_ratio=sharpe,
        daily_snapshots=[
            DailySnapshot(
                date="2025-01-02",
                total_value=Decimal(str(capital)),
                cash=Decimal(str(capital)),
                holdings={},
                active_signals=0,
            )
        ],
        total_trades_executed=10,
    )


@pytest.fixture
def store(tmp_path):
    """Create a BacktestResultStore using a temp directory."""
    return BacktestResultStore(base_dir=str(tmp_path / "bt_results"))


class TestBacktestResultStore:
    def test_save_and_load(self, store):
        """Save a result and load it back — should be identical."""
        result = _make_result(sharpe=1.8, total_return=30.0)
        result_id = store.save(result, label="test_run")

        assert result_id is not None
        assert "test_run" in result_id

        loaded = store.load(result_id)
        assert loaded is not None
        assert loaded.sharpe_ratio == pytest.approx(1.8, abs=0.01)
        assert loaded.total_return_pct == pytest.approx(30.0, abs=0.01)
        assert loaded.total_trades_executed == 10

    def test_list_results(self, store):
        """Listed results should be ordered most recent first."""
        r1 = _make_result(sharpe=1.0)
        r2 = _make_result(sharpe=2.0)

        id1 = store.save(r1, label="first")
        id2 = store.save(r2, label="second")

        results = store.list_results()
        assert len(results) == 2
        # Most recent first
        assert results[0]["id"] == id2
        assert results[1]["id"] == id1

    def test_list_results_limit(self, store):
        """list_results should respect the limit parameter."""
        for i in range(5):
            store.save(_make_result(sharpe=float(i)))

        results = store.list_results(limit=3)
        assert len(results) == 3

    def test_delete(self, store):
        """Deleted results should not appear in list or load."""
        result = _make_result()
        result_id = store.save(result)

        assert store.delete(result_id) is True
        assert store.load(result_id) is None
        assert len(store.list_results()) == 0

    def test_delete_nonexistent(self, store):
        """Deleting a nonexistent ID should return False."""
        assert store.delete("nonexistent_id") is False

    def test_load_nonexistent(self, store):
        """Loading a nonexistent ID should return None."""
        assert store.load("nonexistent_id") is None

    def test_compare_two_results(self, store):
        """compare() should return metric deltas between two results."""
        r1 = _make_result(sharpe=1.0, total_return=10.0, max_dd=5.0)
        r2 = _make_result(sharpe=2.0, total_return=20.0, max_dd=8.0)

        id1 = store.save(r1, label="baseline")
        id2 = store.save(r2, label="improved")

        comparison = store.compare(id1, id2)
        assert comparison is not None
        assert comparison["delta"]["sharpe_ratio"] == pytest.approx(1.0, abs=0.01)
        assert comparison["delta"]["total_return_pct"] == pytest.approx(10.0, abs=0.01)
        assert comparison["delta"]["max_drawdown_pct"] == pytest.approx(3.0, abs=0.01)

    def test_compare_nonexistent(self, store):
        """compare() with invalid IDs should return None."""
        r1 = _make_result()
        id1 = store.save(r1)
        assert store.compare(id1, "nonexistent") is None

    def test_file_id_contains_sharpe(self, store):
        """File ID should contain the Sharpe ratio for quick identification."""
        result = _make_result(sharpe=1.23)
        result_id = store.save(result)
        assert "sr1.23" in result_id

    def test_json_file_is_valid(self, store):
        """Saved JSON file should be valid and parseable."""
        result = _make_result()
        result_id = store.save(result)

        filepath = os.path.join(store.base_dir, f"{result_id}.json")
        assert os.path.exists(filepath)

        with open(filepath) as f:
            data = json.load(f)

        assert "config" in data
        assert "final_value" in data
        assert "sharpe_ratio" in data

    def test_index_persistence(self, store):
        """Index should survive store recreation."""
        result = _make_result()
        result_id = store.save(result)

        # Recreate store pointing to same directory
        store2 = BacktestResultStore(base_dir=store.base_dir)
        results = store2.list_results()
        assert len(results) == 1
        assert results[0]["id"] == result_id

    def test_path_traversal_attempts_rejected(self, store):
        """Path traversal sequences (e.g. ../../) must be safely rejected."""
        assert store.load("../../etc/passwd") is None
        assert store.load("..\\..\\windows\\win.ini") is None
        assert store.load("bt_valid/../../../secret") is None
        assert store.delete("../../etc/passwd") is False
        assert store.compare("../../id1", "../../id2") is None

    def test_rename_backtest(self, store):
        """Renaming a backtest should update label in file and index."""
        result = _make_result()
        result_id = store.save(result, label="old_name")

        assert store.rename(result_id, "new_name") is True

        # Check in index
        listed = store.list_results()
        assert len(listed) == 1
        assert listed[0]["label"] == "new_name"

        # Check in loaded json file
        filepath = os.path.join(store.base_dir, f"{result_id}.json")
        with open(filepath, encoding="utf-8") as f:
            data = json.load(f)
        assert data.get("label") == "new_name"

    def test_delete_when_file_already_deleted(self, store):
        """Deleting should succeed and clean index even if file was already removed from disk."""
        result = _make_result()
        result_id = store.save(result, label="to_delete")

        # Manually remove file from disk simulating external deletion
        filepath = os.path.join(store.base_dir, f"{result_id}.json")
        os.remove(filepath)
        assert not os.path.exists(filepath)

        # delete should clean index and return True
        assert store.delete(result_id) is True
        # Index should be empty
        assert len(store._load_index()) == 0

    def test_list_results_self_healing_prunes_missing_files(self, store):
        """list_results should automatically prune orphaned entries whose files were deleted."""
        r1 = _make_result(sharpe=1.0)
        r2 = _make_result(sharpe=2.0)

        id1 = store.save(r1, label="surviving")
        id2 = store.save(r2, label="manually_deleted")

        # Manually delete id2's file
        filepath2 = os.path.join(store.base_dir, f"{id2}.json")
        os.remove(filepath2)

        # list_results should only return id1 and prune id2 from index
        results = store.list_results()
        assert len(results) == 1
        assert results[0]["id"] == id1

        # Re-check raw index on disk
        index_data = store._load_index()
        assert len(index_data) == 1
        assert index_data[0]["id"] == id1

    def test_save_persists_funds_in_index(self, store):
        """save() should extract and persist funds field in index metadata."""
        r = _make_result()
        r.config.benchmark_tickers = ["IPB", "TIE"]
        rid = store.save(r)

        results = store.list_results()
        assert len(results) == 1
        assert results[0]["id"] == rid
        assert results[0]["funds"] == "IPB-TIE"

    def test_same_second_saves_generate_unique_ids(self, store, monkeypatch):
        """Two saves occurring with identical metadata should generate distinct unique IDs."""
        from datetime import datetime

        frozen_time = datetime(2026, 9, 1, 12, 0, 0)

        class MockDatetime:
            @classmethod
            def now(cls):
                return frozen_time

            @classmethod
            def fromisoformat(cls, val):
                return datetime.fromisoformat(val)

        monkeypatch.setattr("src.backtest.result_store.datetime", MockDatetime)

        r1 = _make_result(sharpe=1.5)
        r2 = _make_result(sharpe=1.5)

        id1 = store.save(r1, label="run")
        id2 = store.save(r2, label="run")

        assert id1 != id2
        assert id1.startswith("bt_20260901_120000_run_sr1.50")
        assert id2.startswith("bt_20260901_120000_run_sr1.50_")

        results = store.list_results()
        assert len(results) == 2
        ids = {r["id"] for r in results}
        assert id1 in ids
        assert id2 in ids

    def test_list_results_self_healing_deduplicates_index(self, store):
        """If _index.json has corrupted duplicate entries for the same ID, list_results should deduplicate it."""
        r = _make_result(sharpe=1.8)
        rid = store.save(r, label="unique_run")

        # Manually inject duplicate entry into _index.json
        index_data = store._load_index()
        assert len(index_data) == 1
        # Duplicate the item with an older saved_at
        duplicate_entry = dict(index_data[0])
        duplicate_entry["saved_at"] = "2026-01-01T00:00:00"
        index_data.append(duplicate_entry)

        # Write corrupted index with duplicates
        store._index = index_data
        store._save_index()
        assert len(store._load_index()) == 2

        # list_results should self-heal and return only 1 result
        results = store.list_results()
        assert len(results) == 1
        assert results[0]["id"] == rid

        # Disk index should now also be cleaned
        cleaned_index = store._load_index()
        assert len(cleaned_index) == 1
        assert cleaned_index[0]["id"] == rid


class TestOptimizerResultStore:
    @pytest.fixture
    def opt_store(self, tmp_path):
        return OptimizerResultStore(base_dir=str(tmp_path / "opt_results"))

    def test_same_second_optimizer_saves_generate_unique_ids(
        self, opt_store, monkeypatch
    ):
        """Two optimizer saves occurring with identical metadata should generate distinct unique IDs."""
        from datetime import datetime

        frozen_time = datetime(2026, 9, 1, 12, 0, 0)

        class MockDatetime:
            @classmethod
            def now(cls):
                return frozen_time

            @classmethod
            def fromisoformat(cls, val):
                return datetime.fromisoformat(val)

        monkeypatch.setattr("src.backtest.result_store.datetime", MockDatetime)

        res1 = OptimizationResult(
            best_params={"rsi_oversold": 25},
            best_score=2.0,
            objective="sharpe",
            method="grid",
            total_combinations_tested=10,
            execution_time_seconds=1.0,
        )
        res2 = OptimizationResult(
            best_params={"rsi_oversold": 30},
            best_score=2.0,
            objective="sharpe",
            method="grid",
            total_combinations_tested=10,
            execution_time_seconds=1.0,
        )

        id1 = opt_store.save(res1, label="study")
        id2 = opt_store.save(res2, label="study")

        assert id1 != id2
        assert id1.startswith("opt_20260901_120000_study_grid_sharpe_s2.00")
        assert id2.startswith("opt_20260901_120000_study_grid_sharpe_s2.00_")

        results = opt_store.list_results()
        assert len(results) == 2

    def test_optimizer_list_results_self_healing_deduplicates(self, opt_store):
        """Corrupted optimizer index with duplicates should be self-healed on list_results."""
        res = OptimizationResult(
            best_params={"rsi_oversold": 25},
            best_score=2.0,
            objective="sharpe",
            method="grid",
            total_combinations_tested=10,
            execution_time_seconds=1.0,
        )
        study_id = opt_store.save(res, label="opt_run")

        index_data = opt_store._load_index()
        assert len(index_data) == 1
        duplicate = dict(index_data[0])
        duplicate["saved_at"] = "2026-01-01T00:00:00"
        index_data.append(duplicate)

        opt_store._index = index_data
        opt_store._save_index()
        assert len(opt_store._load_index()) == 2

        results = opt_store.list_results()
        assert len(results) == 1
        assert results[0]["id"] == study_id

        assert len(opt_store._load_index()) == 1
