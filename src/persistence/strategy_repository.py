from __future__ import annotations

import json
import logging
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

from src.core.models import (
    AssetTaxonomy,
    ShadowHolding,
    ShadowSnapshot,
    ShadowTrade,
    StrategyProfile,
    StrategyProfileStatus,
)
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

logger = logging.getLogger(__name__)


class StrategyProfileRepository:
    """Repository for managing Strategy Profiles and Model Registry lifecycle."""

    def __init__(self, adapter: SQLiteAdapter):
        self.adapter = adapter

    def save(self, profile: StrategyProfile) -> None:
        """Insert or update a StrategyProfile record."""
        query = """
        INSERT OR REPLACE INTO strategy_profiles (
            id, name, taxonomy, status, source_study_id, params,
            dsr_p_value, wfe, plateau_breadth, cliff_risk,
            created_at, promoted_at, promoted_by, baseline_daily_returns
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        params_json = json.dumps(profile.params, ensure_ascii=False)
        returns_json = json.dumps(profile.baseline_daily_returns or [])
        created_at_str = (
            profile.created_at.isoformat()
            if isinstance(profile.created_at, datetime)
            else str(profile.created_at)
        )
        promoted_at_str = (
            profile.promoted_at.isoformat() if profile.promoted_at is not None else None
        )

        with self.adapter.conn:
            self.adapter.conn.execute(
                query,
                (
                    profile.id,
                    profile.name,
                    profile.taxonomy.value,
                    profile.status.value,
                    profile.source_study_id,
                    params_json,
                    profile.dsr_p_value,
                    profile.wfe,
                    profile.plateau_breadth,
                    profile.cliff_risk,
                    created_at_str,
                    promoted_at_str,
                    profile.promoted_by,
                    returns_json,
                ),
            )

    def get_by_id(self, profile_id: str) -> StrategyProfile | None:
        """Fetch a strategy profile by primary key ID."""
        query = "SELECT * FROM strategy_profiles WHERE id = ?"
        cursor = self.adapter.conn.execute(query, (profile_id,))
        row = cursor.fetchone()
        if not row:
            return None
        return self._row_to_profile(row)

    def get_active_by_taxonomy(self, taxonomy: AssetTaxonomy) -> StrategyProfile | None:
        """Fetch the current ACTIVE profile for a specific asset taxonomy."""
        query = "SELECT * FROM strategy_profiles WHERE taxonomy = ? AND status = 'ACTIVE' ORDER BY COALESCE(promoted_at, created_at) DESC LIMIT 1"
        cursor = self.adapter.conn.execute(query, (taxonomy.value,))
        row = cursor.fetchone()
        if not row:
            return None
        return self._row_to_profile(row)

    def list_profiles(
        self,
        taxonomy: AssetTaxonomy | None = None,
        status: StrategyProfileStatus | None = None,
    ) -> list[StrategyProfile]:
        """List strategy profiles filtered by taxonomy and/or lifecycle status."""
        query = "SELECT * FROM strategy_profiles WHERE 1=1"
        params: list[Any] = []
        if taxonomy is not None:
            query += " AND taxonomy = ?"
            params.append(taxonomy.value)
        if status is not None:
            query += " AND status = ?"
            params.append(status.value)
        query += " ORDER BY created_at DESC"

        cursor = self.adapter.conn.execute(query, tuple(params))
        return [self._row_to_profile(r) for r in cursor.fetchall()]

    def activate_profile(self, profile_id: str, promoted_by: str | None = None) -> bool:
        """
        Atomically promotes profile to ACTIVE, archiving any previously ACTIVE profile for that taxonomy.
        """
        target = self.get_by_id(profile_id)
        if not target:
            return False

        now_str = datetime.now(UTC).isoformat()
        with self.adapter.conn:
            # 1. Archive previously active profiles for this taxonomy
            self.adapter.conn.execute(
                "UPDATE strategy_profiles SET status = 'ARCHIVED' WHERE taxonomy = ? AND status = 'ACTIVE'",
                (target.taxonomy.value,),
            )
            # 2. Activate target profile
            self.adapter.conn.execute(
                "UPDATE strategy_profiles SET status = 'ACTIVE', promoted_at = ?, promoted_by = ? WHERE id = ?",
                (now_str, promoted_by, profile_id),
            )
        return True

    def rollback_profile(self, taxonomy: AssetTaxonomy) -> StrategyProfile | None:
        """
        Rolls back the active profile to the most recently promoted ARCHIVED profile for that taxonomy.
        If no ARCHIVED profile exists, safely restores the standard empirical baseline preset profile.
        """
        query = "SELECT * FROM strategy_profiles WHERE taxonomy = ? AND status = 'ARCHIVED' ORDER BY promoted_at DESC LIMIT 1"
        cursor = self.adapter.conn.execute(query, (taxonomy.value,))
        row = cursor.fetchone()
        if row:
            archived_profile = self._row_to_profile(row)
            success = self.activate_profile(
                archived_profile.id, promoted_by="ROLLBACK_ACTION"
            )
            if success:
                return self.get_by_id(archived_profile.id)

        # Fallback to standard baseline preset if no previous archive exists
        from src.market.universes import (
            STANDARD_TAXONOMY_PRESETS,
            MarketUniverseProvider,
        )

        preset = MarketUniverseProvider.get_preset_by_taxonomy(taxonomy)
        if preset is None:
            preset = STANDARD_TAXONOMY_PRESETS[AssetTaxonomy.DEFENSIVE_MACRO]

        fallback_params: dict[str, Any] = {
            "rsi_oversold": preset.rsi_oversold,
            "dip_buy_atr_multiplier": preset.dip_buy_atr_multiplier,
            "profit_take_atr_multiplier": preset.profit_take_atr_multiplier,
            "profit_take_ratio": preset.profit_take_ratio,
            "trailing_stop_atr_multiplier": preset.trailing_stop_atr_multiplier,
            "sma_short_period": preset.sma_short,
            "sma_long_period": preset.sma_long,
            "cooldown_days": preset.cooldown_days,
        }

        baseline_profile = StrategyProfile(
            id=f"preset_baseline_{taxonomy.value.lower()}",
            name=f"Standart {preset.name} (Fabrika Ayarı)",
            taxonomy=taxonomy,
            status=StrategyProfileStatus.STAGED,
            params=fallback_params,
            created_at=datetime.now(UTC),
            promoted_at=None,
            promoted_by="SYSTEM_PRESET_BASELINE",
        )
        self.save(baseline_profile)
        self.activate_profile(baseline_profile.id, promoted_by="ROLLBACK_TO_BASELINE")
        return self.get_by_id(baseline_profile.id)

    def archive_profile(self, profile_id: str) -> bool:
        """Demote a profile to ARCHIVED status."""
        query = "UPDATE strategy_profiles SET status = 'ARCHIVED' WHERE id = ?"
        with self.adapter.conn:
            cursor = self.adapter.conn.execute(query, (profile_id,))
            return cursor.rowcount > 0

    def delete(self, profile_id: str) -> bool:
        """Delete a strategy profile by ID."""
        with self.adapter.conn:
            cursor = self.adapter.conn.execute(
                "DELETE FROM strategy_profiles WHERE id = ?", (profile_id,)
            )
            return cursor.rowcount > 0

    @staticmethod
    def _row_to_profile(row: Any) -> StrategyProfile:
        params_dict = {}
        try:
            params_dict = json.loads(row[5])
        except Exception:
            params_dict = {}

        created_dt = datetime.now(UTC)
        if row[10]:
            try:
                created_dt = datetime.fromisoformat(row[10])
            except Exception:
                pass

        promoted_dt = None
        if row[11]:
            try:
                promoted_dt = datetime.fromisoformat(row[11])
            except Exception:
                pass

        baseline_returns = []
        if len(row) > 13 and row[13]:
            try:
                baseline_returns = json.loads(row[13])
            except Exception:
                baseline_returns = []

        return StrategyProfile(
            id=str(row[0]),
            name=str(row[1]),
            taxonomy=AssetTaxonomy(row[2]),
            status=StrategyProfileStatus(row[3]),
            source_study_id=str(row[4]) if row[4] else None,
            params=params_dict,
            dsr_p_value=float(row[6]) if row[6] is not None else None,
            wfe=float(row[7]) if row[7] is not None else None,
            plateau_breadth=float(row[8]) if row[8] is not None else None,
            cliff_risk=float(row[9]) if row[9] is not None else None,
            created_at=created_dt,
            promoted_at=promoted_dt,
            promoted_by=str(row[12]) if row[12] else None,
            baseline_daily_returns=baseline_returns,
        )


class ShadowLedgerRepository:
    """Repository for virtual shadow trading snapshots and execution records."""

    def __init__(self, adapter: SQLiteAdapter):
        self.adapter = adapter

    def save_snapshot(self, snapshot: ShadowSnapshot) -> None:
        """Insert or update a shadow ledger snapshot."""
        query = """
        INSERT OR REPLACE INTO shadow_snapshots (
            id, profile_id, snapshot_date, portfolio_value, cash_balance,
            daily_return, tracking_error, is_drift_detected
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """
        date_str = (
            snapshot.snapshot_date.isoformat()
            if isinstance(snapshot.snapshot_date, date)
            else str(snapshot.snapshot_date)
        )
        with self.adapter.conn:
            self.adapter.conn.execute(
                query,
                (
                    snapshot.id,
                    snapshot.profile_id,
                    date_str,
                    float(snapshot.portfolio_value),
                    float(snapshot.cash_balance),
                    float(snapshot.daily_return),
                    float(snapshot.tracking_error),
                    1 if snapshot.is_drift_detected else 0,
                ),
            )

    def get_snapshots(self, profile_id: str, limit: int = 60) -> list[ShadowSnapshot]:
        """Fetch chronological snapshots for a shadow profile."""
        query = "SELECT * FROM shadow_snapshots WHERE profile_id = ? ORDER BY snapshot_date ASC LIMIT ?"
        cursor = self.adapter.conn.execute(query, (profile_id, limit))
        results = []
        for row in cursor.fetchall():
            d = date.today()
            if row[2]:
                try:
                    d = date.fromisoformat(row[2])
                except Exception:
                    pass
            results.append(
                ShadowSnapshot(
                    id=str(row[0]),
                    profile_id=str(row[1]),
                    snapshot_date=d,
                    portfolio_value=Decimal(str(row[3])),
                    cash_balance=Decimal(str(row[4])),
                    daily_return=float(row[5]),
                    tracking_error=float(row[6]),
                    is_drift_detected=bool(row[7]),
                )
            )
        return results

    def save_trade(self, trade: ShadowTrade) -> None:
        """Record a shadow trade."""
        query = """
        INSERT OR REPLACE INTO shadow_trades (
            id, profile_id, trade_date, asset_code, action,
            quantity, price, simulated_price, slippage_pct, amount
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        date_str = (
            trade.trade_date.isoformat()
            if isinstance(trade.trade_date, date)
            else str(trade.trade_date)
        )
        with self.adapter.conn:
            self.adapter.conn.execute(
                query,
                (
                    trade.id,
                    trade.profile_id,
                    date_str,
                    trade.asset_code,
                    trade.action,
                    float(trade.quantity),
                    float(trade.price),
                    float(trade.simulated_price),
                    float(trade.slippage_pct),
                    float(trade.amount),
                ),
            )

    def get_trades(self, profile_id: str, limit: int = 100) -> list[ShadowTrade]:
        """Fetch trades for a shadow profile."""
        query = "SELECT * FROM shadow_trades WHERE profile_id = ? ORDER BY trade_date DESC LIMIT ?"
        cursor = self.adapter.conn.execute(query, (profile_id, limit))
        results = []
        for row in cursor.fetchall():
            d = date.today()
            if row[2]:
                try:
                    d = date.fromisoformat(row[2])
                except Exception:
                    pass
            results.append(
                ShadowTrade(
                    id=str(row[0]),
                    profile_id=str(row[1]),
                    trade_date=d,
                    asset_code=str(row[3]),
                    action=str(row[4]),
                    quantity=float(row[5]),
                    price=float(row[6]),
                    simulated_price=float(row[7]),
                    slippage_pct=float(row[8]),
                    amount=float(row[9]),
                )
            )
        return results

    def save_shadow_holding(self, holding: ShadowHolding) -> None:
        """Insert or update a shadow holding."""
        query = """
        INSERT OR REPLACE INTO shadow_holdings (
            profile_id, asset_code, quantity, cost_basis, updated_at
        ) VALUES (?, ?, ?, ?, ?)
        """
        updated_at_str = (
            holding.updated_at.isoformat()
            if isinstance(holding.updated_at, datetime)
            else str(holding.updated_at)
        )
        with self.adapter.conn:
            self.adapter.conn.execute(
                query,
                (
                    holding.profile_id,
                    holding.asset_code,
                    float(holding.quantity),
                    float(holding.cost_basis),
                    updated_at_str,
                ),
            )

    def get_shadow_holdings(self, profile_id: str) -> list[ShadowHolding]:
        """Fetch all current virtual holdings for a shadow profile."""
        query = "SELECT profile_id, asset_code, quantity, cost_basis, updated_at FROM shadow_holdings WHERE profile_id = ?"
        cursor = self.adapter.conn.execute(query, (profile_id,))
        results = []
        for row in cursor.fetchall():
            dt = datetime.now(UTC)
            if row[4]:
                try:
                    dt = datetime.fromisoformat(row[4])
                except Exception:
                    pass
            results.append(
                ShadowHolding(
                    profile_id=str(row[0]),
                    asset_code=str(row[1]),
                    quantity=Decimal(str(row[2])),
                    cost_basis=Decimal(str(row[3])),
                    updated_at=dt,
                )
            )
        return results

    def delete_shadow_holding(self, profile_id: str, asset_code: str) -> bool:
        """Delete a virtual holding from a shadow profile."""
        with self.adapter.conn:
            cursor = self.adapter.conn.execute(
                "DELETE FROM shadow_holdings WHERE profile_id = ? AND asset_code = ?",
                (profile_id, asset_code),
            )
            return cursor.rowcount > 0
