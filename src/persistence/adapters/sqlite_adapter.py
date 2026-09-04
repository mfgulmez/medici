import json
import logging
import os
import sqlite3
import time
import typing
from datetime import date, datetime
from decimal import Decimal

from src.core.models import (
    AnomalyResolution,
    AnomalyType,
    AssetTaxonomy,
    AssetType,
    Holding,
    KAPDisclosure,
    ModelPortfolio,
    PortfolioSnapshot,
    PriceAnomalyRecord,
    PriceSnapshot,
    Signal,
    SignalType,
    SubscriptionStatus,
    Trade,
    TradeAction,
    User,
    UserTier,
)
from src.core.ports import StoragePort
from src.core.resilience import sqlite_retry


class SQLiteAdapter(StoragePort):
    """
    SQLite implementation of the StoragePort.
    Handles data persistence for the medici tracking system.
    """

    def __init__(self, db_path: str):
        """
        Initialize the SQLite adapter.

        Args:
            db_path (str): The path to the SQLite database file.
        """
        self.db_path = db_path
        os.makedirs(os.path.dirname(os.path.abspath(db_path)), exist_ok=True)
        self.conn = sqlite3.connect(db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        # SQLite Hardening PRAGMAs
        self.conn.execute("PRAGMA journal_mode=WAL")
        self.conn.execute("PRAGMA busy_timeout=5000")
        self.conn.execute("PRAGMA synchronous=NORMAL")
        self.conn.execute("PRAGMA wal_autocheckpoint=1000")
        self.conn.execute("PRAGMA cache_size=-8000")
        self.conn.execute("PRAGMA auto_vacuum=INCREMENTAL")
        self.conn.execute("PRAGMA foreign_keys=ON")
        self.conn.execute("PRAGMA temp_store=MEMORY")
        self._run_migrations()
        try:
            os.chmod(db_path, 0o600)
        except OSError:
            pass

    def get_db_size_mb(self) -> float:
        """Returns database file size in megabytes."""
        try:
            if os.path.exists(self.db_path):
                return round(os.path.getsize(self.db_path) / (1024 * 1024), 2)
        except Exception as _e:
            pass
        return 0.0

    def check_health(self) -> bool:
        """Probes database connection readiness."""
        try:
            row = self.conn.execute("SELECT 1").fetchone()
            return row is not None and row[0] == 1
        except Exception as e:
            logging.getLogger(__name__).error(f"SQLite health check failed: {e}")
            return False

    def execute_timed(
        self, query: str, params: tuple[typing.Any, ...] = ()
    ) -> sqlite3.Cursor:
        """Executes query and logs warning if execution duration exceeds slow query threshold (200ms)."""
        start = time.perf_counter()
        cursor = self.conn.execute(query, params)
        elapsed_ms = (time.perf_counter() - start) * 1000
        if elapsed_ms > 200.0:
            logging.getLogger(__name__).warning(
                f"[SLOW_QUERY] SQLite query took {elapsed_ms:.1f}ms (threshold: 200ms): {query[:100]}"
            )
        return cursor

    @sqlite_retry()
    def _run_migrations(self) -> None:
        """Run the schema migrations in order with tracking in atomic transactions."""
        with self.conn:
            self.conn.execute(
                """
                CREATE TABLE IF NOT EXISTS schema_migrations (
                    filename TEXT PRIMARY KEY,
                    applied_at TEXT NOT NULL
                )
                """
            )
        applied = {
            row[0]
            for row in self.conn.execute(
                "SELECT filename FROM schema_migrations"
            ).fetchall()
        }

        migrations_dir = os.path.join(os.path.dirname(__file__), "..", "migrations")
        sql_files = sorted(
            [f for f in os.listdir(migrations_dir) if f.endswith(".sql")]
        )
        for sql_file in sql_files:
            if sql_file in applied:
                continue
            migration_path = os.path.join(migrations_dir, sql_file)
            with open(migration_path, encoding="utf-8") as f:
                script = f.read()
            statements = [stmt.strip() for stmt in script.split(";") if stmt.strip()]
            with self.conn:
                for stmt in statements:
                    self.conn.execute(stmt)
                self.conn.execute(
                    "INSERT INTO schema_migrations (filename, applied_at) VALUES (?, ?)",
                    (sql_file, datetime.now().isoformat()),
                )

    @sqlite_retry()
    def run_maintenance(self) -> None:
        """Performs storage quota enforcement and incremental vacuuming."""
        from src.core.storage_quota import StorageQuotaManager

        quota_manager = StorageQuotaManager()
        quota_manager.enforce_snapshot_retention(self.conn)
        quota_manager.vacuum_database(self.conn)

    def close(self) -> None:
        """Close the database connection."""
        self.conn.close()

    @sqlite_retry()
    def save_trade(self, trade: Trade) -> None:
        """Save a trade to the database."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO trades (id, asset_code, asset_type, action, quantity, price, date, notes)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    trade.id,
                    trade.asset_code,
                    trade.asset_type.value,
                    trade.action.value,
                    str(trade.quantity),
                    str(trade.price),
                    trade.date.isoformat(),
                    getattr(trade, "notes", ""),
                ),
            )

    def get_trades(self, limit: int | None = None) -> list[Trade]:
        """Retrieve trades from the database, sorted by date descending."""
        cur = self.conn.cursor()
        if limit is not None:
            query = "SELECT * FROM trades ORDER BY date DESC LIMIT ?"
            cur.execute(query, (int(limit),))
        else:
            query = "SELECT * FROM trades ORDER BY date DESC"
            cur.execute(query)
        return [
            Trade(
                id=row["id"],
                asset_code=row["asset_code"],
                asset_type=AssetType(row["asset_type"]),
                action=TradeAction(row["action"]),
                quantity=Decimal(row["quantity"]),
                price=Decimal(row["price"]),
                date=datetime.fromisoformat(row["date"]),
            )
            for row in cur.fetchall()
        ]

    @sqlite_retry()
    def save_holding(self, holding: Holding) -> None:
        """Save or update a holding."""
        with self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO holdings (asset_code, asset_type, quantity, cost_basis, purchase_date)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    holding.asset_code,
                    holding.asset_type.value,
                    str(holding.quantity),
                    str(holding.cost_basis),
                    holding.purchase_date.isoformat(),
                ),
            )

    def get_holdings(self) -> list[Holding]:
        """Retrieve all current holdings."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM holdings")
        return [
            Holding(
                asset_code=row["asset_code"],
                asset_type=AssetType(row["asset_type"]),
                quantity=Decimal(row["quantity"]),
                cost_basis=Decimal(row["cost_basis"]),
                purchase_date=datetime.fromisoformat(row["purchase_date"]).date(),
            )
            for row in cur.fetchall()
        ]

    def get_holding(self, asset_code: str) -> Holding | None:
        """Retrieve a specific holding."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM holdings WHERE asset_code = ?", (asset_code,))
        row = cur.fetchone()
        if row:
            return Holding(
                asset_code=row["asset_code"],
                asset_type=AssetType(row["asset_type"]),
                quantity=Decimal(row["quantity"]),
                cost_basis=Decimal(row["cost_basis"]),
                purchase_date=datetime.fromisoformat(row["purchase_date"]).date(),
            )
        return None

    @sqlite_retry()
    def delete_holding(self, asset_code: str) -> None:
        """Delete a holding."""
        with self.conn:
            self.conn.execute(
                "DELETE FROM holdings WHERE asset_code = ?", (asset_code,)
            )

    @sqlite_retry()
    def save_price_snapshot(self, snapshot: PriceSnapshot) -> None:
        """Save a price snapshot."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO price_snapshots (asset_code, price, timestamp)
                VALUES (?, ?, ?)
                """,
                (
                    snapshot.asset_code,
                    str(snapshot.price),
                    snapshot.timestamp.isoformat(),
                ),
            )

    def get_latest_price(self, asset_code: str) -> Decimal | None:
        """Get the latest recorded price for an asset."""
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT price FROM price_snapshots 
            WHERE asset_code = ? 
            ORDER BY timestamp DESC LIMIT 1
            """,
            (asset_code,),
        )
        row = cur.fetchone()
        return Decimal(row["price"]) if row else None

    def get_latest_prices(self, asset_codes: list[str]) -> dict[str, Decimal]:
        """Get the latest recorded prices for multiple assets efficiently."""
        if not asset_codes:
            return {}
        placeholders = ",".join("?" for _ in asset_codes)
        query = f"""
            SELECT asset_code, price FROM price_snapshots
            WHERE (asset_code, timestamp) IN (
                SELECT asset_code, MAX(timestamp)
                FROM price_snapshots
                WHERE asset_code IN ({placeholders})
                GROUP BY asset_code
            )
        """
        cur = self.conn.cursor()
        cur.execute(query, asset_codes)
        return {row["asset_code"]: Decimal(row["price"]) for row in cur.fetchall()}

    @sqlite_retry()
    def save_signal(self, signal: Signal) -> None:
        """Save a trading signal."""
        strat_id = getattr(signal, "strategy_profile_id", None)
        param_hash = getattr(signal, "parameter_hash", "")
        metrics_json = json.dumps(getattr(signal, "trigger_metrics", {}))
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO signals (id, signal_type, asset_code, action, confidence, message, created_at, is_active, strategy_profile_id, parameter_hash, trigger_metrics)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET
                    signal_type = excluded.signal_type,
                    asset_code = excluded.asset_code,
                    action = excluded.action,
                    confidence = excluded.confidence,
                    message = excluded.message,
                    is_active = excluded.is_active,
                    strategy_profile_id = excluded.strategy_profile_id,
                    parameter_hash = excluded.parameter_hash,
                    trigger_metrics = excluded.trigger_metrics
                """,
                (
                    signal.id,
                    signal.signal_type.value,
                    signal.asset_code,
                    signal.action.value,
                    signal.confidence,
                    signal.message,
                    signal.created_at.isoformat(),
                    1 if getattr(signal, "is_active", True) else 0,
                    strat_id,
                    param_hash,
                    metrics_json,
                ),
            )

    def get_signals(self, active_only: bool = True) -> list[Signal]:
        """Retrieve all trading signals."""
        cur = self.conn.cursor()
        if active_only:
            cur.execute("SELECT * FROM signals WHERE is_active = 1")
        else:
            cur.execute("SELECT * FROM signals")
        signals = []
        for row in cur.fetchall():
            row_keys = row.keys()
            trigger_metrics = {}
            if "trigger_metrics" in row_keys and row["trigger_metrics"]:
                try:
                    trigger_metrics = json.loads(row["trigger_metrics"])
                except Exception:
                    trigger_metrics = {}

            signals.append(
                Signal(
                    id=row["id"],
                    signal_type=SignalType(row["signal_type"]),
                    asset_code=row["asset_code"],
                    action=TradeAction(row["action"]),
                    confidence=int(row["confidence"])
                    if row["confidence"] is not None
                    and str(row["confidence"]).lstrip("-").isdigit()
                    else 50,
                    message=row["message"],
                    created_at=datetime.fromisoformat(row["created_at"]),
                    is_active=bool(row["is_active"]),
                    strategy_profile_id=row["strategy_profile_id"]
                    if "strategy_profile_id" in row_keys
                    else None,
                    parameter_hash=row["parameter_hash"]
                    if "parameter_hash" in row_keys and row["parameter_hash"]
                    else "",
                    trigger_metrics=trigger_metrics,
                )
            )
        return signals

    def get_signal(self, signal_id: str) -> Signal | None:
        """Retrieve a specific trading signal by ID."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM signals WHERE id = ?", (signal_id,))
        row = cur.fetchone()
        if row:
            row_keys = row.keys()
            trigger_metrics = {}
            if "trigger_metrics" in row_keys and row["trigger_metrics"]:
                try:
                    trigger_metrics = json.loads(row["trigger_metrics"])
                except Exception:
                    trigger_metrics = {}

            return Signal(
                id=row["id"],
                signal_type=SignalType(row["signal_type"]),
                asset_code=row["asset_code"],
                action=TradeAction(row["action"]),
                confidence=int(row["confidence"])
                if row["confidence"] is not None
                and str(row["confidence"]).lstrip("-").isdigit()
                else 50,
                message=row["message"],
                created_at=datetime.fromisoformat(row["created_at"]),
                is_active=bool(row["is_active"]),
                strategy_profile_id=row["strategy_profile_id"]
                if "strategy_profile_id" in row_keys
                else None,
                parameter_hash=row["parameter_hash"]
                if "parameter_hash" in row_keys and row["parameter_hash"]
                else "",
                trigger_metrics=trigger_metrics,
            )
        return None

    @sqlite_retry()
    def deactivate_signals_for_asset(self, asset_code: str) -> None:
        """Deactivate all active signals for an asset once a trade is executed."""
        with self.conn:
            self.conn.execute(
                "UPDATE signals SET is_active = 0 WHERE asset_code = ?", (asset_code,)
            )

    @sqlite_retry()
    def deactivate_active_signals_by_taxonomy(
        self, taxonomy: AssetTaxonomy, exempt_profile_id: str | None = None
    ) -> int:
        """
        Deactivates all active signals for a taxonomy cluster upon model promotion or rollback,
        strictly preserving emergency circuit breaker signals (STOP_LOSS, HIGH_VOLATILITY).
        """
        from src.signals.engine import SignalEngine

        active_signals = self.get_signals(active_only=True)
        deactivated_ids: list[str] = []

        for sig in active_signals:
            if exempt_profile_id and sig.strategy_profile_id == exempt_profile_id:
                continue
            if sig.signal_type in (SignalType.STOP_LOSS, SignalType.HIGH_VOLATILITY):
                continue
            asset_tax = SignalEngine.resolve_asset_taxonomy(sig.asset_code)
            if asset_tax == taxonomy and sig.id:
                deactivated_ids.append(sig.id)

        if not deactivated_ids:
            return 0

        with self.conn:
            placeholders = ",".join("?" for _ in deactivated_ids)
            self.conn.execute(
                f"UPDATE signals SET is_active = 0 WHERE id IN ({placeholders})",
                tuple(deactivated_ids),
            )

        return len(deactivated_ids)

    @sqlite_retry()
    def delete_signal(self, signal_id: str) -> None:
        """Delete a trading signal."""
        with self.conn:
            self.conn.execute("DELETE FROM signals WHERE id = ?", (signal_id,))

    def get_latest_signal_date(self, asset_code: str, action: str) -> datetime | None:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT created_at FROM signals 
            WHERE asset_code = ? AND action = ? 
            ORDER BY created_at DESC LIMIT 1
            """,
            (asset_code, action if isinstance(action, str) else action.value),
        )
        row = cur.fetchone()
        if row:
            return datetime.fromisoformat(row["created_at"])
        return None

    @sqlite_retry()
    def save_portfolio_snapshot(self, snapshot: PortfolioSnapshot) -> None:
        """Save a portfolio snapshot."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO portfolio_snapshots (timestamp, total_value, holdings_json, allocation_json, daily_pnl)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    snapshot.timestamp.isoformat(),
                    str(snapshot.total_value),
                    json.dumps(snapshot.holdings, default=str),
                    json.dumps(snapshot.allocation, default=str),
                    str(snapshot.daily_pnl),
                ),
            )

    def get_portfolio_snapshots(
        self, start: date | None = None, end: date | None = None
    ) -> list[PortfolioSnapshot]:
        """Retrieve portfolio snapshots with safe parameterized date filtering."""
        cur = self.conn.cursor()
        conditions = []
        params: list[str] = []

        if start:
            conditions.append("timestamp >= ?")
            params.append(start.isoformat())
        if end:
            conditions.append("timestamp <= ?")
            params.append(end.isoformat())

        query = "SELECT * FROM portfolio_snapshots"
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY timestamp ASC"

        cur.execute(query, params)
        snapshots = []
        for row in cur.fetchall():
            raw_holdings = (
                json.loads(row["holdings_json"]) if row["holdings_json"] else {}
            )
            if isinstance(raw_holdings, dict):
                parsed_holdings = {k: Decimal(str(v)) for k, v in raw_holdings.items()}
            elif isinstance(raw_holdings, list):
                parsed_holdings = {}
                for item in raw_holdings:
                    if isinstance(item, dict) and "asset_code" in item:
                        qty = item.get("quantity") or item.get("current_value") or "0"
                        parsed_holdings[item["asset_code"]] = Decimal(str(qty))
                    elif isinstance(item, (list, tuple)) and len(item) == 2:
                        parsed_holdings[str(item[0])] = Decimal(str(item[1]))
            else:
                parsed_holdings = {}

            raw_alloc = (
                json.loads(row["allocation_json"]) if row["allocation_json"] else {}
            )
            if isinstance(raw_alloc, dict):
                parsed_alloc = {str(k): float(v) for k, v in raw_alloc.items()}
            else:
                parsed_alloc = {}

            snapshots.append(
                PortfolioSnapshot(
                    timestamp=datetime.fromisoformat(row["timestamp"]),
                    total_value=Decimal(row["total_value"]),
                    holdings=parsed_holdings,
                    allocation=parsed_alloc,
                    daily_pnl=Decimal(row["daily_pnl"]),
                )
            )
        return snapshots

    def get_price_history(
        self, asset_code: str, start: date, end: date
    ) -> list[PriceSnapshot]:
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT * FROM price_snapshots 
            WHERE asset_code = ? AND timestamp BETWEEN ? AND ?
            ORDER BY timestamp ASC
            """,
            (asset_code, start.isoformat(), end.isoformat()),
        )
        return [
            PriceSnapshot(
                asset_code=row["asset_code"],
                price=Decimal(row["price"]),
                timestamp=datetime.fromisoformat(row["timestamp"]),
            )
            for row in cur.fetchall()
        ]

    def get_cash_balance(self) -> Decimal:
        """Get the current cash balance."""
        cur = self.conn.execute("SELECT balance FROM cash_balance WHERE id = 1")
        row = cur.fetchone()
        if row:
            return Decimal(row["balance"])
        return Decimal("0")

    @sqlite_retry()
    def set_cash_balance(self, amount: Decimal) -> None:
        """Set the cash balance (upsert)."""
        with self.conn:
            self.conn.execute(
                """INSERT INTO cash_balance (id, balance, last_updated) VALUES (1, ?, ?)
                   ON CONFLICT(id) DO UPDATE SET balance = excluded.balance, last_updated = excluded.last_updated""",
                (str(amount), datetime.now().isoformat()),
            )

    # Sync Subsystem persistence methods
    @sqlite_retry()
    def save_sync_log(self, log: typing.Any) -> None:
        """Saves a sync log entry to the database."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO sync_log (source, status, started_at, completed_at, summary, error_detail)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (
                    log.source,
                    log.status,
                    log.started_at.isoformat(),
                    log.completed_at.isoformat() if log.completed_at else None,
                    log.summary,
                    log.error_detail,
                ),
            )

    def get_sync_logs(self, limit: int = 20) -> list[typing.Any]:
        """Retrieves recent sync log entries."""
        from src.sync.models import SyncLog

        cur = self.conn.cursor()
        cur.execute("SELECT * FROM sync_log ORDER BY started_at DESC LIMIT ?", (limit,))
        return [
            SyncLog(
                id=row["id"],
                source=row["source"],
                status=row["status"],
                started_at=datetime.fromisoformat(row["started_at"]),
                completed_at=datetime.fromisoformat(row["completed_at"])
                if row["completed_at"]
                else None,
                summary=row["summary"],
                error_detail=row["error_detail"],
            )
            for row in cur.fetchall()
        ]

    @sqlite_retry()
    def save_pending_trade(self, trade: typing.Any) -> None:
        """Saves a pending trade to the database."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO pending_trades (id, asset_code, asset_type, action, quantity, price, date, source, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(id) DO UPDATE SET status = excluded.status
                """,
                (
                    trade.id,
                    trade.asset_code,
                    trade.asset_type.value,
                    trade.action.value,
                    str(trade.quantity),
                    str(trade.price),
                    trade.date.isoformat(),
                    trade.source,
                    trade.status,
                    trade.created_at.isoformat()
                    if trade.created_at
                    else datetime.now().isoformat(),
                ),
            )

    def get_pending_trades(self, include_rejected: bool = False) -> list[typing.Any]:
        """Retrieves pending trades (optionally including rejected trades for deduplication)."""
        from src.sync.models import PendingTrade

        cur = self.conn.cursor()
        if include_rejected:
            query = "SELECT * FROM pending_trades WHERE status IN ('pending', 'rejected') ORDER BY date DESC"
        else:
            query = "SELECT * FROM pending_trades WHERE status = 'pending' ORDER BY date DESC"
        cur.execute(query)
        return [
            PendingTrade(
                id=row["id"],
                asset_code=row["asset_code"],
                asset_type=AssetType(row["asset_type"]),
                action=TradeAction(row["action"]),
                quantity=Decimal(row["quantity"]),
                price=Decimal(row["price"]),
                date=datetime.fromisoformat(row["date"]),
                source=row["source"],
                status=row["status"],
                created_at=datetime.fromisoformat(row["created_at"])
                if row["created_at"]
                else None,
            )
            for row in cur.fetchall()
        ]

    @sqlite_retry()
    def update_pending_trade_status(self, trade_id: str, status: str) -> None:
        """Updates status of a pending trade."""
        with self.conn:
            self.conn.execute(
                "UPDATE pending_trades SET status = ? WHERE id = ?", (status, trade_id)
            )

    @sqlite_retry()
    def save_kap_disclosure(self, disc: KAPDisclosure) -> None:
        """Save a KAP disclosure to the database."""
        with self.conn:
            self.conn.execute(
                """
                INSERT OR REPLACE INTO kap_disclosures (
                    id, disclosure_index, stock_code, company_name, subject, summary, 
                    publish_date, disclosure_class, event_type, sentiment, impact_score, 
                    summary_tr, urgency, is_processed, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    disc.id,
                    disc.disclosure_index,
                    disc.stock_code,
                    disc.company_name,
                    disc.subject,
                    disc.summary,
                    disc.publish_date.isoformat(),
                    disc.disclosure_class,
                    disc.event_type,
                    disc.sentiment,
                    disc.impact_score,
                    disc.summary_tr,
                    disc.urgency,
                    1 if disc.is_processed else 0,
                    datetime.now().isoformat(),
                ),
            )

    def get_kap_disclosures(self, limit: int = 50) -> list[KAPDisclosure]:
        """Retrieve recent KAP disclosures."""
        cur = self.conn.cursor()
        cur.execute(
            """
            SELECT * FROM kap_disclosures 
            ORDER BY publish_date DESC LIMIT ?
            """,
            (limit,),
        )
        return [
            KAPDisclosure(
                id=row["id"],
                disclosure_index=row["disclosure_index"],
                stock_code=row["stock_code"],
                company_name=row["company_name"],
                subject=row["subject"],
                summary=row["summary"],
                publish_date=datetime.fromisoformat(row["publish_date"]),
                disclosure_class=row["disclosure_class"],
                event_type=row["event_type"],
                sentiment=row["sentiment"],
                impact_score=row["impact_score"],
                summary_tr=row["summary_tr"],
                urgency=row["urgency"],
                is_processed=bool(row["is_processed"]),
            )
            for row in cur.fetchall()
        ]

    def get_last_disclosure_index(self) -> int:
        """Get the highest disclosure index stored in the database."""
        cur = self.conn.cursor()
        cur.execute("SELECT MAX(disclosure_index) as max_idx FROM kap_disclosures")
        row = cur.fetchone()
        return row["max_idx"] if row and row["max_idx"] is not None else 0

    def has_kap_disclosure(self, disclosure_index: int) -> bool:
        """Check if a KAP disclosure with the given index exists."""
        cur = self.conn.cursor()
        cur.execute(
            "SELECT 1 FROM kap_disclosures WHERE disclosure_index = ?",
            (disclosure_index,),
        )
        return cur.fetchone() is not None

    # Pending Settlements (Valörlü İşlemler) Methods
    @sqlite_retry()
    def save_pending_settlement(
        self,
        id: str,
        trade_id: str,
        asset_code: str,
        action: str,
        amount: Decimal,
        settlement_date: str,
    ) -> None:
        """Save a pending valör settlement."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO pending_settlements (id, trade_id, asset_code, action, amount, settlement_date, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?, 'PENDING', ?)
                """,
                (
                    id,
                    trade_id,
                    asset_code,
                    action,
                    str(amount),
                    settlement_date,
                    datetime.now().isoformat(),
                ),
            )

    def get_pending_settlements(self) -> list[dict[typing.Any, typing.Any]]:
        """Retrieve all active pending settlements."""
        cur = self.conn.cursor()
        cur.execute(
            "SELECT * FROM pending_settlements WHERE status = 'PENDING' ORDER BY settlement_date ASC"
        )
        res = []
        for row in cur.fetchall():
            d = dict(row)
            if d.get("amount") is not None:
                d["amount"] = Decimal(str(d["amount"]))
            res.append(d)
        return res

    @sqlite_retry()
    def settle_pending_settlement(self, id: str) -> None:
        """Mark a pending settlement as SETTLED."""
        with self.conn:
            self.conn.execute(
                "UPDATE pending_settlements SET status = 'SETTLED' WHERE id = ?", (id,)
            )

    @sqlite_retry()
    def delete_pending_settlement(self, id: str) -> None:
        """Delete a pending settlement."""
        with self.conn:
            self.conn.execute("DELETE FROM pending_settlements WHERE id = ?", (id,))

    def get_pending_cash(self) -> Decimal:
        """Get total pending cash balance from active settlements with exact Decimal precision."""
        cur = self.conn.cursor()
        cur.execute("SELECT amount FROM pending_settlements WHERE status = 'PENDING'")
        return sum(
            (Decimal(row["amount"]) for row in cur.fetchall() if row["amount"]),
            Decimal("0"),
        )

    @sqlite_retry()
    def create_user(self, user: User) -> User:
        """Persist a new user entity."""
        with self.conn:
            self.conn.execute(
                """
                INSERT INTO users (
                    id, email, password_hash, name, tier, subscription_status,
                    trial_ends_at, current_period_ends_at, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    user.id,
                    user.email.lower().strip(),
                    user.password_hash,
                    user.name,
                    user.tier.value,
                    user.subscription_status.value,
                    user.trial_ends_at.isoformat() if user.trial_ends_at else None,
                    user.current_period_ends_at.isoformat()
                    if user.current_period_ends_at
                    else None,
                    user.created_at.isoformat(),
                    user.updated_at.isoformat(),
                ),
            )
        return user

    def get_user_by_id(self, user_id: str) -> User | None:
        """Fetch user by ID."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cur.fetchone()
        if not row:
            return None
        return self._row_to_user(row)

    def get_user_by_email(self, email: str) -> User | None:
        """Fetch user by email (case-insensitive)."""
        cur = self.conn.cursor()
        cur.execute("SELECT * FROM users WHERE email = ?", (email.lower().strip(),))
        row = cur.fetchone()
        if not row:
            return None
        return self._row_to_user(row)

    @sqlite_retry()
    def update_user_subscription(
        self,
        user_id: str,
        tier: UserTier,
        status: SubscriptionStatus,
        trial_ends_at: datetime | None = None,
        current_period_ends_at: datetime | None = None,
    ) -> bool:
        """Update a user's subscription tier, status, and period timestamps."""
        with self.conn:
            cur = self.conn.execute(
                """
                UPDATE users SET
                    tier = ?,
                    subscription_status = ?,
                    trial_ends_at = ?,
                    current_period_ends_at = ?,
                    updated_at = ?
                WHERE id = ?
                """,
                (
                    tier.value,
                    status.value,
                    trial_ends_at.isoformat() if trial_ends_at else None,
                    current_period_ends_at.isoformat()
                    if current_period_ends_at
                    else None,
                    datetime.now().isoformat(),
                    user_id,
                ),
            )
            return bool(cur.rowcount > 0)

    def get_daily_quota_count(
        self, user_id: str, quota_key: str, usage_date: str
    ) -> int:
        """Get daily quota consumption for a user on a given date (YYYY-MM-DD)."""
        cur = self.conn.cursor()
        cur.execute(
            "SELECT count FROM user_daily_quotas WHERE user_id = ? AND quota_key = ? AND usage_date = ?",
            (user_id, quota_key, usage_date),
        )
        row = cur.fetchone()
        return int(row["count"]) if row else 0

    @sqlite_retry()
    def increment_daily_quota(
        self, user_id: str, quota_key: str, usage_date: str, amount: int = 1
    ) -> int:
        """Atomically increment and return the daily quota consumption."""
        now_iso = datetime.now().isoformat()
        with self.conn:
            # Ensure the user row exists so the FK on user_daily_quotas is satisfied.
            self.conn.execute(
                """
                INSERT OR IGNORE INTO users (
                    id, email, password_hash, name, tier,
                    subscription_status, created_at, updated_at
                ) VALUES (?, ?, '', ?, 'free', 'active', ?, ?)
                """,
                (user_id, f"{user_id}@placeholder", user_id, now_iso, now_iso),
            )
            self.conn.execute(
                """
                INSERT INTO user_daily_quotas (user_id, quota_key, usage_date, count)
                VALUES (?, ?, ?, ?)
                ON CONFLICT(user_id, quota_key, usage_date)
                DO UPDATE SET count = count + excluded.count
                """,
                (user_id, quota_key, usage_date, amount),
            )
            cur = self.conn.execute(
                "SELECT count FROM user_daily_quotas WHERE user_id = ? AND quota_key = ? AND usage_date = ?",
                (user_id, quota_key, usage_date),
            )
            row = cur.fetchone()
            return int(row["count"]) if row else amount

    def _row_to_user(self, row: sqlite3.Row) -> User:
        return User(
            id=str(row["id"]),
            email=str(row["email"]),
            password_hash=str(row["password_hash"]),
            name=str(row["name"]),
            tier=UserTier(row["tier"]),
            subscription_status=SubscriptionStatus(row["subscription_status"]),
            trial_ends_at=datetime.fromisoformat(row["trial_ends_at"])
            if row["trial_ends_at"]
            else None,
            current_period_ends_at=datetime.fromisoformat(row["current_period_ends_at"])
            if row["current_period_ends_at"]
            else None,
            created_at=datetime.fromisoformat(row["created_at"]),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    @sqlite_retry()
    def save_anomalies(self, records: list[PriceAnomalyRecord]) -> None:
        """Save price anomalies to the database."""
        if not records:
            return
        with self.conn:
            for r in records:
                self.conn.execute(
                    """
                    INSERT OR REPLACE INTO price_anomalies (
                        id, asset_code, asset_type, anomaly_date, raw_price,
                        imputed_price, z_score, anomaly_type, resolution, details, created_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        r.id,
                        r.asset_code,
                        r.asset_type.value
                        if hasattr(r.asset_type, "value")
                        else str(r.asset_type),
                        r.anomaly_date.strftime("%Y-%m-%d")
                        if isinstance(r.anomaly_date, (date, datetime))
                        else str(r.anomaly_date),
                        str(r.raw_price),
                        str(r.imputed_price),
                        float(r.z_score),
                        r.anomaly_type.value
                        if hasattr(r.anomaly_type, "value")
                        else str(r.anomaly_type),
                        r.resolution.value
                        if hasattr(r.resolution, "value")
                        else str(r.resolution),
                        r.details,
                        r.created_at.isoformat()
                        if hasattr(r.created_at, "isoformat")
                        else str(r.created_at),
                    ),
                )

    @sqlite_retry()
    def get_anomalies(
        self, asset_code: str | None = None, limit: int = 100
    ) -> list[PriceAnomalyRecord]:
        """Fetch recorded price anomalies."""
        if asset_code:
            cur = self.conn.execute(
                """
                SELECT id, asset_code, asset_type, anomaly_date, raw_price,
                       imputed_price, z_score, anomaly_type, resolution, details, created_at
                FROM price_anomalies
                WHERE asset_code = ?
                ORDER BY anomaly_date DESC
                LIMIT ?
                """,
                (asset_code, limit),
            )
        else:
            cur = self.conn.execute(
                """
                SELECT id, asset_code, asset_type, anomaly_date, raw_price,
                       imputed_price, z_score, anomaly_type, resolution, details, created_at
                FROM price_anomalies
                ORDER BY anomaly_date DESC
                LIMIT ?
                """,
                (limit,),
            )

        records: list[PriceAnomalyRecord] = []
        for row in cur.fetchall():
            records.append(
                PriceAnomalyRecord(
                    id=str(row["id"]),
                    asset_code=str(row["asset_code"]),
                    asset_type=AssetType(row["asset_type"])
                    if row["asset_type"] in [e.value for e in AssetType]
                    else AssetType.EQUITY,
                    anomaly_date=datetime.strptime(
                        row["anomaly_date"], "%Y-%m-%d"
                    ).date()
                    if "-" in row["anomaly_date"]
                    else date.today(),
                    raw_price=Decimal(str(row["raw_price"])),
                    imputed_price=Decimal(str(row["imputed_price"])),
                    z_score=float(row["z_score"]),
                    anomaly_type=AnomalyType(row["anomaly_type"]),
                    resolution=AnomalyResolution(row["resolution"]),
                    details=str(row["details"]),
                    created_at=datetime.fromisoformat(row["created_at"]),
                )
            )
        return records

    @sqlite_retry()
    def save_model_portfolio(self, portfolio: ModelPortfolio) -> None:
        """Persist or update a ModelPortfolio record."""
        query = """
        INSERT INTO model_portfolios (
            id, name, source_study_id, taxonomy_bounds, asset_weights,
            rebalance_drift_threshold, is_active, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(id) DO UPDATE SET
            name = excluded.name,
            source_study_id = excluded.source_study_id,
            taxonomy_bounds = excluded.taxonomy_bounds,
            asset_weights = excluded.asset_weights,
            rebalance_drift_threshold = excluded.rebalance_drift_threshold,
            is_active = excluded.is_active,
            updated_at = excluded.updated_at
        """
        taxonomy_bounds_json = json.dumps(portfolio.taxonomy_bounds, ensure_ascii=False)
        asset_weights_json = json.dumps(portfolio.asset_weights, ensure_ascii=False)
        created_at_str = (
            portfolio.created_at.isoformat()
            if hasattr(portfolio.created_at, "isoformat")
            else str(portfolio.created_at)
        )
        updated_at_str = (
            portfolio.updated_at.isoformat()
            if hasattr(portfolio.updated_at, "isoformat")
            else str(portfolio.updated_at)
        )
        with self.conn:
            self.conn.execute(
                query,
                (
                    portfolio.id,
                    portfolio.name,
                    portfolio.source_study_id,
                    taxonomy_bounds_json,
                    asset_weights_json,
                    portfolio.rebalance_drift_threshold,
                    1 if portfolio.is_active else 0,
                    created_at_str,
                    updated_at_str,
                ),
            )

    def _row_to_model_portfolio(self, row: sqlite3.Row) -> ModelPortfolio:
        created_at = (
            datetime.fromisoformat(row["created_at"])
            if isinstance(row["created_at"], str)
            else row["created_at"]
        )
        updated_at = (
            datetime.fromisoformat(row["updated_at"])
            if isinstance(row["updated_at"], str)
            else row["updated_at"]
        )
        return ModelPortfolio(
            id=str(row["id"]),
            name=str(row["name"]),
            source_study_id=str(row["source_study_id"])
            if row["source_study_id"] is not None
            else None,
            taxonomy_bounds=json.loads(row["taxonomy_bounds"])
            if row["taxonomy_bounds"]
            else {},
            asset_weights=json.loads(row["asset_weights"])
            if row["asset_weights"]
            else {},
            rebalance_drift_threshold=float(row["rebalance_drift_threshold"]),
            is_active=bool(row["is_active"]),
            created_at=created_at,
            updated_at=updated_at,
        )

    @sqlite_retry()
    def get_model_portfolio(self, portfolio_id: str) -> ModelPortfolio | None:
        """Fetch a model portfolio by ID."""
        cur = self.conn.execute(
            """
            SELECT id, name, source_study_id, taxonomy_bounds, asset_weights,
                   rebalance_drift_threshold, is_active, created_at, updated_at
            FROM model_portfolios
            WHERE id = ?
            """,
            (portfolio_id,),
        )
        row = cur.fetchone()
        if row is None:
            return None
        return self._row_to_model_portfolio(row)

    @sqlite_retry()
    def get_active_model_portfolio(self) -> ModelPortfolio | None:
        """Fetch the currently active model portfolio."""
        cur = self.conn.execute(
            """
            SELECT id, name, source_study_id, taxonomy_bounds, asset_weights,
                   rebalance_drift_threshold, is_active, created_at, updated_at
            FROM model_portfolios
            WHERE is_active = 1
            LIMIT 1
            """
        )
        row = cur.fetchone()
        if row is None:
            return None
        return self._row_to_model_portfolio(row)

    @sqlite_retry()
    def list_model_portfolios(self) -> list[ModelPortfolio]:
        """Fetch all model portfolios ordered by creation date descending."""
        cur = self.conn.execute(
            """
            SELECT id, name, source_study_id, taxonomy_bounds, asset_weights,
                   rebalance_drift_threshold, is_active, created_at, updated_at
            FROM model_portfolios
            ORDER BY created_at DESC
            """
        )
        return [self._row_to_model_portfolio(row) for row in cur.fetchall()]

    @sqlite_retry()
    def activate_model_portfolio(self, portfolio_id: str) -> None:
        """Atomically activate a model portfolio while deactivating all others."""
        now_str = datetime.now().isoformat()
        with self.conn:
            self.conn.execute(
                "UPDATE model_portfolios SET is_active = 0, updated_at = ? WHERE is_active = 1",
                (now_str,),
            )
            self.conn.execute(
                "UPDATE model_portfolios SET is_active = 1, updated_at = ? WHERE id = ?",
                (now_str, portfolio_id),
            )

    @sqlite_retry()
    def delete_model_portfolio(self, portfolio_id: str) -> None:
        """Delete a model portfolio by ID."""
        with self.conn:
            self.conn.execute(
                "DELETE FROM model_portfolios WHERE id = ?",
                (portfolio_id,),
            )
