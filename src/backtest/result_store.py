"""
Persistent storage for backtest results using JSON files.

Each backtest result is saved as a self-contained JSON file under
data/backtest_results/ with a descriptive filename and metadata index.
"""

import json
import logging
import os
import typing
import uuid
from datetime import datetime
from decimal import Decimal
from typing import Any

from filelock import FileLock

from src.backtest.models import BacktestResult, OptimizationResult

logger = logging.getLogger(__name__)


class _DecimalEncoder(json.JSONEncoder):
    """JSON encoder that handles Decimal values."""

    def default(self, obj: typing.Any) -> typing.Any:
        if isinstance(obj, Decimal):
            return float(obj)
        return super().default(obj)


def _sanitize_floats(obj: typing.Any) -> typing.Any:
    """Recursively replace NaN, Inf, and -Inf with None for JSON compliance."""
    import math

    if isinstance(obj, float):
        if math.isnan(obj) or math.isinf(obj):
            return None
        return obj
    elif isinstance(obj, dict):
        return {k: _sanitize_floats(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_sanitize_floats(v) for v in obj]
    return obj


class BacktestResultStore:
    """
    JSON-based persistent storage for backtest results.

    Files are stored under base_dir with format:
        bt_{timestamp}_{funds}_{sharpe}.json

    An index file (_index.json) maintains lightweight metadata
    for fast listing without loading full result files.
    """

    def __init__(self, base_dir: str = "data/backtest_results"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self._index_path = os.path.join(self.base_dir, "_index.json")
        self._lock_path = os.path.join(self.base_dir, "_index.json.lock")
        self._index = self._load_index()

    def _load_index(self) -> list[dict[typing.Any, typing.Any]]:
        """Load or initialize the results index."""
        if os.path.exists(self._index_path):
            try:
                with open(self._index_path, encoding="utf-8") as f:
                    data = json.load(f)
                    return typing.cast(
                        list[dict[typing.Any, typing.Any]], _sanitize_floats(data)
                    )
            except (OSError, json.JSONDecodeError):
                logger.warning("Corrupted backtest index, reinitializing.")
        return []

    def _save_index(self) -> None:
        """Persist the index to disk with atomic write."""
        sanitized = _sanitize_floats(self._index)
        temp_path = self._index_path + f".tmp.{uuid.uuid4().hex}"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(sanitized, f, indent=2, ensure_ascii=False)
            os.replace(temp_path, self._index_path)
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise e

    def _generate_id(self, result: BacktestResult, label: str | None = None) -> str:
        """Generate a descriptive file ID from result metadata."""
        import math

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        # Extract fund codes from trade log or config
        funds_str = "mixed"
        if result.trade_log:
            codes = sorted(set(t.asset_code for t in result.trade_log))[:3]
            if codes:
                funds_str = "-".join(codes)

        sharpe_val = (
            result.sharpe_ratio
            if (result.sharpe_ratio and not math.isnan(result.sharpe_ratio))
            else 0.0
        )
        sharpe_str = f"sr{sharpe_val:.2f}"

        if label:
            safe_label = "".join(c for c in label if c.isalnum() or c in "-_")[:20]
            return f"bt_{ts}_{safe_label}_{sharpe_str}"

        return f"bt_{ts}_{funds_str}_{sharpe_str}"

    def save(self, result: BacktestResult, label: str | None = None) -> str:
        """
        Save a backtest result as JSON.
        """
        import math

        result_id = self._generate_id(result, label)
        filepath = os.path.join(self.base_dir, f"{result_id}.json")

        # Serialize using Pydantic's model_dump and sanitize floats
        data = _sanitize_floats(result.model_dump(mode="json"))

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, cls=_DecimalEncoder, indent=2, ensure_ascii=False)

        def safe_float(v: typing.Any) -> float:
            if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
                return 0.0
            return float(v)

        # Update index
        meta = {
            "id": result_id,
            "saved_at": datetime.now().isoformat(),
            "label": label,
            "start_date": str(result.config.start_date),
            "end_date": str(result.config.end_date),
            "initial_capital": safe_float(result.config.initial_capital),
            "final_value": safe_float(result.final_value),
            "total_return_pct": safe_float(result.total_return_pct),
            "pure_trading_return_pct": safe_float(result.pure_trading_return_pct),
            "cash_yield_return_pct": safe_float(result.cash_yield_return_pct),
            "sharpe_ratio": safe_float(result.sharpe_ratio),
            "sortino_ratio": safe_float(result.sortino_ratio),
            "max_drawdown_pct": safe_float(result.max_drawdown_pct),
            "total_trades": result.total_trades_executed,
            "file_size_kb": round(os.path.getsize(filepath) / 1024, 1),
        }

        with FileLock(self._lock_path):
            self._index = self._load_index()
            self._index.append(meta)
            self._save_index()

        logger.info(f"Saved backtest result: {result_id} ({meta['file_size_kb']}KB)")
        return result_id

    def _clean_id(self, result_id: str) -> str:
        """Strip file extension and path components to get clean ID."""
        if not result_id or not isinstance(result_id, str):
            return ""
        name = os.path.basename(result_id).strip()
        if name.endswith(".json"):
            name = name[:-5]
        return name

    def list_results(self, limit: int = 20) -> list[dict[typing.Any, typing.Any]]:
        """
        List saved results with summary metadata, newest first.
        Self-healing: prunes orphaned entries whose JSON files no longer exist.
        """
        with FileLock(self._lock_path):
            self._index = self._load_index()
            valid_index = []
            has_orphans = False

            for r in self._index:
                rid = r.get("id")
                if not rid:
                    has_orphans = True
                    continue
                filepath = self._resolve_safe_path(rid)
                if filepath and os.path.exists(filepath):
                    valid_index.append(r)
                else:
                    has_orphans = True

            if has_orphans:
                self._index = valid_index
                self._save_index()

        sorted_results = sorted(
            self._index, key=lambda x: x.get("saved_at", ""), reverse=True
        )
        return typing.cast(
            list[dict[typing.Any, typing.Any]], _sanitize_floats(sorted_results[:limit])
        )

    def _resolve_safe_path(self, result_id: str) -> str | None:
        """Validate result_id format and ensure resolved path is strictly contained in base_dir."""
        import re
        from pathlib import Path

        cleaned_id = self._clean_id(result_id)
        if not cleaned_id or not re.match(r"^bt_[A-Za-z0-9_\-\.]+$", cleaned_id):
            return None
        target_path = Path(self.base_dir) / f"{cleaned_id}.json"
        try:
            resolved = target_path.resolve()
            base_resolved = Path(self.base_dir).resolve()
            if not resolved.is_relative_to(base_resolved):
                return None
            return str(resolved)
        except (ValueError, OSError):
            return None


    def load(self, result_id: str) -> BacktestResult | None:
        """
        Load a saved result by ID.

        Returns None if the file doesn't exist or ID is invalid.
        """
        filepath = self._resolve_safe_path(result_id)
        if not filepath or not os.path.exists(filepath):
            logger.warning(f"Backtest result not found or invalid ID: {result_id}")
            return None

        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
            sanitized = _sanitize_floats(data)
            return BacktestResult.model_validate(sanitized)
        except Exception as e:
            logger.error(f"Failed to load backtest result {result_id}: {e}")
            return None

    def compare(self, id1: str, id2: str) -> dict[str, Any] | None:
        """
        Compare two backtest results and return metric deltas.

        Returns a dict with 'result_a', 'result_b', and 'delta' keys.
        """
        r1 = self.load(id1)
        r2 = self.load(id2)

        if not r1 or not r2:
            return None

        metrics_to_compare = [
            "total_return_pct",
            "max_drawdown_pct",
            "sharpe_ratio",
            "sortino_ratio",
            "calmar_ratio",
            "var_95",
            "cvar_95",
            "omega_ratio",
            "profit_factor",
            "win_rate",
            "expectancy",
            "alpha",
            "beta",
            "information_ratio",
            "tracking_error",
        ]

        delta = {}
        summary_a = {}
        summary_b = {}

        for m in metrics_to_compare:
            val_a = getattr(r1, m, None)
            val_b = getattr(r2, m, None)

            if val_a is not None:
                summary_a[m] = float(val_a)
            if val_b is not None:
                summary_b[m] = float(val_b)

            if val_a is not None and val_b is not None:
                delta[m] = float(val_b) - float(val_a)

        return {
            "id_a": id1,
            "id_b": id2,
            "result_a": summary_a,
            "result_b": summary_b,
            "delta": delta,
            "config_a": {
                "start_date": str(r1.config.start_date),
                "end_date": str(r1.config.end_date),
                "initial_capital": float(r1.config.initial_capital),
            },
            "config_b": {
                "start_date": str(r2.config.start_date),
                "end_date": str(r2.config.end_date),
                "initial_capital": float(r2.config.initial_capital),
            },
            "daily_snapshots_a": [
                s.model_dump(mode="json") for s in getattr(r1, "daily_snapshots", [])
            ]
            if hasattr(r1, "daily_snapshots")
            else [],
            "daily_snapshots_b": [
                s.model_dump(mode="json") for s in getattr(r2, "daily_snapshots", [])
            ]
            if hasattr(r2, "daily_snapshots")
            else [],
        }

    def delete(self, result_id: str) -> bool:
        """
        Delete a saved result by ID.
        Deletes the file if present and removes the entry from the index.
        Returns True if either the file or the index entry was removed.
        """
        cleaned_id = self._clean_id(result_id)
        if not cleaned_id:
            return False

        filepath = self._resolve_safe_path(cleaned_id)
        file_deleted = False
        if filepath and os.path.exists(filepath):
            try:
                os.remove(filepath)
                file_deleted = True
            except OSError as e:
                logger.error(f"Failed to remove backtest file {filepath}: {e}")

        index_deleted = False
        with FileLock(self._lock_path):
            self._index = self._load_index()
            before_count = len(self._index)
            self._index = [
                r for r in self._index if self._clean_id(r.get("id", "")) != cleaned_id
            ]
            if len(self._index) < before_count:
                index_deleted = True
                self._save_index()

        if file_deleted or index_deleted:
            logger.info(f"Deleted backtest result: {cleaned_id}")
            return True
        return False

    def rename(self, result_id: str, new_label: str) -> bool:
        """
        Update label of a saved backtest result in both the file and index.
        """
        cleaned_id = self._clean_id(result_id)
        if not cleaned_id:
            return False

        filepath = self._resolve_safe_path(cleaned_id)
        label_str = new_label.strip() if new_label is not None else ""

        file_updated = False
        if filepath and os.path.exists(filepath):
            try:
                with open(filepath, encoding="utf-8") as f:
                    data = json.load(f)
                data["label"] = label_str
                sanitized = _sanitize_floats(data)
                temp_path = filepath + f".tmp.{uuid.uuid4().hex}"
                with open(temp_path, "w", encoding="utf-8") as f:
                    json.dump(sanitized, f, cls=_DecimalEncoder, indent=2, ensure_ascii=False)
                os.replace(temp_path, filepath)
                file_updated = True
            except Exception as e:
                logger.error(f"Failed to update label in backtest file {filepath}: {e}")

        index_updated = False
        with FileLock(self._lock_path):
            self._index = self._load_index()
            for r in self._index:
                if self._clean_id(r.get("id", "")) == cleaned_id:
                    r["label"] = label_str
                    index_updated = True
            if index_updated:
                self._save_index()

        return file_updated or index_updated


class OptimizerResultStore:
    """
    JSON-based persistent storage for parameter optimization studies.

    Files are stored under base_dir with format:
        opt_{timestamp}_{method}_{objective}_{score}.json

    An index file (_index.json) maintains lightweight metadata
    for fast listing without loading full study candidate matrices.
    """

    def __init__(self, base_dir: str = "data/optimizer_results"):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self._index_path = os.path.join(self.base_dir, "_index.json")
        self._lock_path = os.path.join(self.base_dir, "_index.json.lock")
        self._index = self._load_index()

    def _load_index(self) -> list[dict[typing.Any, typing.Any]]:
        """Load or initialize the optimizer index."""
        if os.path.exists(self._index_path):
            try:
                with open(self._index_path, encoding="utf-8") as f:
                    data = json.load(f)
                    return typing.cast(
                        list[dict[typing.Any, typing.Any]], _sanitize_floats(data)
                    )
            except (OSError, json.JSONDecodeError):
                logger.warning("Corrupted optimizer index, reinitializing.")
        return []

    def _save_index(self) -> None:
        """Persist the index to disk with atomic write."""
        sanitized = _sanitize_floats(self._index)
        temp_path = self._index_path + f".tmp.{uuid.uuid4().hex}"
        try:
            with open(temp_path, "w", encoding="utf-8") as f:
                json.dump(sanitized, f, indent=2, ensure_ascii=False)
            os.replace(temp_path, self._index_path)
        except Exception as e:
            if os.path.exists(temp_path):
                os.remove(temp_path)
            raise e

    def _generate_id(
        self, result: OptimizationResult | dict[str, Any], label: str | None = None
    ) -> str:
        """Generate a descriptive file ID from optimization study metadata."""
        import math

        ts = datetime.now().strftime("%Y%m%d_%H%M%S")

        method = (
            getattr(result, "method", None)
            or (result.get("method") if isinstance(result, dict) else "opt")
            or "opt"
        )
        safe_method = "".join(c for c in str(method) if c.isalnum() or c in "-_")[:10]

        objective = (
            getattr(result, "objective", None)
            or (result.get("objective") if isinstance(result, dict) else "sharpe")
            or "sharpe"
        )
        safe_obj = "".join(c for c in str(objective) if c.isalnum() or c in "-_")[:10]

        score = (
            getattr(result, "best_score", None)
            if not isinstance(result, dict)
            else result.get("best_score")
        )
        if score is None or not isinstance(score, (int, float)) or math.isnan(score):
            score_val = 0.0
        else:
            score_val = float(score)

        score_str = f"s{score_val:.2f}"

        if label:
            safe_label = "".join(c for c in label if c.isalnum() or c in "-_")[:20]
            return f"opt_{ts}_{safe_label}_{safe_method}_{safe_obj}_{score_str}"

        return f"opt_{ts}_{safe_method}_{safe_obj}_{score_str}"

    def save(
        self,
        result: OptimizationResult | dict[str, Any],
        req_params: dict[str, Any] | None = None,
        label: str | None = None,
        max_history: int = 50,
    ) -> str:
        """
        Save an optimization study as JSON.
        """
        import math

        result_id = self._generate_id(result, label)
        filepath = os.path.join(self.base_dir, f"{result_id}.json")

        if isinstance(result, OptimizationResult):
            raw_data = result.model_dump(mode="json")
        else:
            raw_data = dict(result)

        if req_params:
            raw_data["request_params"] = req_params

        data = _sanitize_floats(raw_data)

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, cls=_DecimalEncoder, indent=2, ensure_ascii=False)

        def safe_float(v: typing.Any) -> float | None:
            if v is None:
                return None
            try:
                val = float(v)
                return 0.0 if (math.isnan(val) or math.isinf(val)) else val
            except (ValueError, TypeError):
                return None

        best_score = safe_float(
            getattr(result, "best_score", None)
            if not isinstance(result, dict)
            else result.get("best_score")
        ) or 0.0

        p_val = safe_float(
            getattr(result, "p_value", None)
            if not isinstance(result, dict)
            else result.get("p_value")
        )

        stability = safe_float(
            getattr(result, "stability_score", None)
            if not isinstance(result, dict)
            else result.get("stability_score")
        )

        method_str = str(
            getattr(result, "method", "")
            if not isinstance(result, dict)
            else result.get("method", "")
        )
        obj_str = str(
            getattr(result, "objective", "")
            if not isinstance(result, dict)
            else result.get("objective", "")
        )
        total_evals = int(
            getattr(result, "total_combinations_tested", 0)
            if not isinstance(result, dict)
            else result.get("total_combinations_tested", 0)
        )
        exec_time = safe_float(
            getattr(result, "execution_time_seconds", 0.0)
            if not isinstance(result, dict)
            else result.get("execution_time_seconds", 0.0)
        ) or 0.0

        best_params = (
            getattr(result, "best_params", {})
            if not isinstance(result, dict)
            else result.get("best_params", {})
        )
        top_candidates = (
            getattr(result, "top_candidates", [])
            if not isinstance(result, dict)
            else result.get("top_candidates", [])
        )
        is_significant = (
            getattr(result, "is_statistically_significant", None)
            if not isinstance(result, dict)
            else result.get("is_statistically_significant")
        )

        funds_list = req_params.get("funds_to_trade", []) if req_params else []

        meta = {
            "id": result_id,
            "saved_at": datetime.now().isoformat(),
            "label": label,
            "method": method_str,
            "objective": obj_str,
            "best_score": best_score,
            "best_params": best_params,
            "total_combinations_tested": total_evals,
            "execution_time_seconds": round(exec_time, 2),
            "p_value": p_val,
            "is_statistically_significant": is_significant,
            "stability_score": stability,
            "top_candidates_count": len(top_candidates),
            "funds": funds_list,
            "file_size_kb": round(os.path.getsize(filepath) / 1024, 1),
        }

        with FileLock(self._lock_path):
            self._index = self._load_index()
            self._index.append(meta)
            if len(self._index) > max_history:
                self._index = sorted(
                    self._index, key=lambda x: x.get("saved_at", ""), reverse=True
                )[:max_history]
            self._save_index()

        logger.info(f"Saved optimizer result: {result_id} ({meta['file_size_kb']}KB)")
        return result_id

    def _clean_id(self, result_id: str) -> str:
        """Strip file extension and path components to get clean ID."""
        if not result_id or not isinstance(result_id, str):
            return ""
        name = os.path.basename(result_id).strip()
        if name.endswith(".json"):
            name = name[:-5]
        return name

    def list_results(self, limit: int = 20) -> list[dict[typing.Any, typing.Any]]:
        """
        List saved optimizer studies with summary metadata, newest first.
        Self-healing: prunes orphaned entries whose JSON files no longer exist.
        """
        with FileLock(self._lock_path):
            self._index = self._load_index()
            valid_index = []
            has_orphans = False

            for r in self._index:
                rid = r.get("id")
                if not rid:
                    has_orphans = True
                    continue
                filepath = self._resolve_safe_path(rid)
                if filepath and os.path.exists(filepath):
                    valid_index.append(r)
                else:
                    has_orphans = True

            if has_orphans:
                self._index = valid_index
                self._save_index()

        sorted_results = sorted(
            self._index, key=lambda x: x.get("saved_at", ""), reverse=True
        )
        return typing.cast(
            list[dict[typing.Any, typing.Any]], _sanitize_floats(sorted_results[:limit])
        )

    def _resolve_safe_path(self, result_id: str) -> str | None:
        """Validate result_id format and ensure resolved path is strictly contained in base_dir."""
        import re
        from pathlib import Path

        cleaned_id = self._clean_id(result_id)
        if not cleaned_id or not re.match(r"^opt_[A-Za-z0-9_\-\.]+$", cleaned_id):
            return None
        target_path = Path(self.base_dir) / f"{cleaned_id}.json"
        try:
            resolved = target_path.resolve()
            base_resolved = Path(self.base_dir).resolve()
            if not resolved.is_relative_to(base_resolved):
                return None
            return str(resolved)
        except (ValueError, OSError):
            return None

    def load(self, result_id: str) -> dict[str, Any] | None:
        """Load a saved optimizer result by ID."""
        filepath = self._resolve_safe_path(result_id)
        if not filepath or not os.path.exists(filepath):
            logger.warning(f"Optimizer result not found or invalid ID: {result_id}")
            return None

        try:
            with open(filepath, encoding="utf-8") as f:
                data = json.load(f)
            return typing.cast(dict[str, Any], _sanitize_floats(data))
        except Exception as e:
            logger.error(f"Failed to load optimizer result {result_id}: {e}")
            return None

    def delete(self, result_id: str) -> bool:
        """
        Delete a saved optimizer result by ID.
        Deletes the file if present and removes the entry from the index.
        Returns True if either the file or the index entry was removed.
        """
        cleaned_id = self._clean_id(result_id)
        if not cleaned_id:
            return False

        filepath = self._resolve_safe_path(cleaned_id)
        file_deleted = False
        if filepath and os.path.exists(filepath):
            try:
                os.remove(filepath)
                file_deleted = True
            except OSError as e:
                logger.error(f"Failed to remove optimizer file {filepath}: {e}")

        index_deleted = False
        with FileLock(self._lock_path):
            self._index = self._load_index()
            before_count = len(self._index)
            self._index = [
                r for r in self._index if self._clean_id(r.get("id", "")) != cleaned_id
            ]
            if len(self._index) < before_count:
                index_deleted = True
                self._save_index()

        if file_deleted or index_deleted:
            logger.info(f"Deleted optimizer result: {cleaned_id}")
            return True
        return False

    def rename(self, result_id: str, new_label: str) -> bool:
        """
        Update label of a saved optimization study in both the file and index.
        """
        cleaned_id = self._clean_id(result_id)
        if not cleaned_id:
            return False

        filepath = self._resolve_safe_path(cleaned_id)
        label_str = new_label.strip() if new_label is not None else ""

        file_updated = False
        if filepath and os.path.exists(filepath):
            try:
                with open(filepath, encoding="utf-8") as f:
                    data = json.load(f)
                data["label"] = label_str
                sanitized = _sanitize_floats(data)
                temp_path = filepath + f".tmp.{uuid.uuid4().hex}"
                with open(temp_path, "w", encoding="utf-8") as f:
                    json.dump(sanitized, f, cls=_DecimalEncoder, indent=2, ensure_ascii=False)
                os.replace(temp_path, filepath)
                file_updated = True
            except Exception as e:
                logger.error(f"Failed to update label in optimizer file {filepath}: {e}")

        index_updated = False
        with FileLock(self._lock_path):
            self._index = self._load_index()
            for r in self._index:
                if self._clean_id(r.get("id", "")) == cleaned_id:
                    r["label"] = label_str
                    index_updated = True
            if index_updated:
                self._save_index()

        return file_updated or index_updated


