import os
import sqlite3
import uuid
from datetime import date, datetime
from decimal import Decimal

from src.core.models import CorporateAction
from src.core.resilience import sqlite_retry


class CorporateActionRepository:
    """Persistent SQLite repository for corporate action events (splits, reverse splits, dividends)."""

    def __init__(self, db_path: str = "data/medici.db") -> None:
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(self.db_path)), exist_ok=True)
        self._init_db()

    @sqlite_retry()
    def _init_db(self) -> None:
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS corporate_actions (
                    id TEXT PRIMARY KEY,
                    asset_code TEXT NOT NULL,
                    action_type TEXT NOT NULL,
                    effective_date TEXT NOT NULL,
                    factor TEXT NOT NULL,
                    cash_amount TEXT DEFAULT '0.0',
                    source TEXT DEFAULT 'AUTO_DETECT',
                    created_at TEXT NOT NULL,
                    UNIQUE(asset_code, effective_date, action_type)
                )
            """)
            conn.execute(
                "CREATE INDEX IF NOT EXISTS idx_corp_actions_asset_date ON corporate_actions(asset_code, effective_date)"
            )
            # Baseline seed: TI3 10,000:1 subdivision on 2025-01-20
            conn.execute(
                """
                INSERT OR IGNORE INTO corporate_actions 
                (id, asset_code, action_type, effective_date, factor, cash_amount, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "corp_ti3_split_20250120",
                    "TI3",
                    "SPLIT",
                    "2025-01-20",
                    "10000.0",
                    "0.0",
                    "SYSTEM_SEED",
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()

    @sqlite_retry()
    def save_action(self, action: CorporateAction, source: str = "AUTO_DETECT") -> str:
        action_id = getattr(action, "id", None) or f"corp_{uuid.uuid4().hex[:12]}"
        eff_date_str = (
            action.effective_date.strftime("%Y-%m-%d")
            if isinstance(action.effective_date, date)
            else str(action.effective_date)[:10]
        )
        factor_str = str(action.split_factor)

        with sqlite3.connect(self.db_path) as conn:
            conn.execute(
                """
                INSERT INTO corporate_actions 
                (id, asset_code, action_type, effective_date, factor, source, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(asset_code, effective_date, action_type) DO UPDATE SET
                factor = excluded.factor
                """,
                (
                    action_id,
                    action.asset_code,
                    action.action_type,
                    eff_date_str,
                    factor_str,
                    source,
                    datetime.now().isoformat(),
                ),
            )
            conn.commit()
        return action_id

    @sqlite_retry()
    def get_actions_for_asset(self, asset_code: str) -> list[CorporateAction]:
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT asset_code, effective_date, action_type, factor FROM corporate_actions WHERE asset_code = ? ORDER BY effective_date ASC",
                (asset_code,),
            )
            rows = cur.fetchall()
            return [
                CorporateAction(
                    asset_code=r[0],
                    effective_date=date.fromisoformat(r[1]),
                    action_type=r[2],
                    split_factor=Decimal(r[3]),
                )
                for r in rows
            ]

    @sqlite_retry()
    def get_all_splits(self) -> dict[str, list[tuple[date, Decimal]]]:
        splits_map: dict[str, list[tuple[date, Decimal]]] = {}
        with sqlite3.connect(self.db_path) as conn:
            cur = conn.cursor()
            cur.execute(
                "SELECT asset_code, effective_date, factor FROM corporate_actions WHERE action_type = 'SPLIT' ORDER BY effective_date ASC"
            )
            for asset_code, eff_date, factor_str in cur.fetchall():
                if asset_code not in splits_map:
                    splits_map[asset_code] = []
                splits_map[asset_code].append(
                    (date.fromisoformat(eff_date), Decimal(factor_str))
                )
        return splits_map
