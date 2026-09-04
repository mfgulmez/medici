from __future__ import annotations

import logging
import uuid
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import numpy as np

from src.core.models import (
    ModelDriftReport,
    ShadowHolding,
    ShadowSnapshot,
    ShadowTrade,
    StrategyProfileStatus,
)
from src.persistence.strategy_repository import (
    ShadowLedgerRepository,
    StrategyProfileRepository,
)

logger = logging.getLogger(__name__)


class ShadowTradingService:
    """
    Manages Shadow / Canary Trading execution lifecycle, tracking error telemetry,
    and statistical model drift detection against backtest simulations.
    """

    def __init__(
        self,
        profile_repo: StrategyProfileRepository,
        shadow_repo: ShadowLedgerRepository,
        market_service: Any,
    ):
        self.profile_repo = profile_repo
        self.shadow_repo = shadow_repo
        self.market_service = market_service

    def record_shadow_trade(
        self,
        profile_id: str,
        trade_date: date,
        asset_code: str,
        action: str,
        quantity: float,
        price: float,
        simulated_price: float,
        amount: float,
    ) -> ShadowTrade:
        """Record an executed shadow trade with slippage analysis."""
        slippage_pct = (
            abs(price - simulated_price) / simulated_price
            if simulated_price > 0
            else 0.0
        )
        trade = ShadowTrade(
            id=f"st_{uuid.uuid4().hex[:8]}",
            profile_id=profile_id,
            trade_date=trade_date,
            asset_code=asset_code,
            action=action.upper(),
            quantity=quantity,
            price=price,
            simulated_price=simulated_price,
            slippage_pct=round(slippage_pct, 4),
            amount=amount,
        )
        self.shadow_repo.save_trade(trade)

        if hasattr(self.shadow_repo, "get_shadow_holdings"):
            current_holdings = self.shadow_repo.get_shadow_holdings(profile_id)
            existing = next(
                (h for h in current_holdings if h.asset_code == asset_code), None
            )
            now = datetime.now(UTC)
            dec_qty = Decimal(str(quantity))
            dec_amt = Decimal(str(amount))
            dec_price = Decimal(str(price))

            if action.upper() == "BUY":
                if existing:
                    new_qty = existing.quantity + dec_qty
                    old_cost = existing.quantity * existing.cost_basis
                    new_cost = (
                        (old_cost + dec_amt) / new_qty
                        if new_qty > Decimal("0")
                        else dec_price
                    )
                    self.shadow_repo.save_shadow_holding(
                        ShadowHolding(
                            profile_id=profile_id,
                            asset_code=asset_code,
                            quantity=new_qty,
                            cost_basis=new_cost,
                            updated_at=now,
                        )
                    )
                else:
                    self.shadow_repo.save_shadow_holding(
                        ShadowHolding(
                            profile_id=profile_id,
                            asset_code=asset_code,
                            quantity=dec_qty,
                            cost_basis=dec_price,
                            updated_at=now,
                        )
                    )
            elif action.upper() == "SELL" and existing:
                rem_qty = existing.quantity - dec_qty
                if rem_qty <= Decimal("0"):
                    self.shadow_repo.delete_shadow_holding(profile_id, asset_code)
                else:
                    self.shadow_repo.save_shadow_holding(
                        ShadowHolding(
                            profile_id=profile_id,
                            asset_code=asset_code,
                            quantity=rem_qty,
                            cost_basis=existing.cost_basis,
                            updated_at=now,
                        )
                    )

        return trade

    def evaluate_tracking_drift(
        self, profile_id: str, backtest_volatility: float = 0.015
    ) -> ModelDriftReport:
        """
        Calculates tracking error drift and slippage against historical backtest expectation (+-2 sigma).
        """
        snapshots = self.shadow_repo.get_snapshots(profile_id, limit=60)
        trades = self.shadow_repo.get_trades(profile_id, limit=100)

        if not snapshots:
            return ModelDriftReport(
                profile_id=profile_id,
                is_drift_detected=False,
                current_tracking_error=0.0,
                max_tracking_error_threshold=round(2.0 * backtest_volatility, 4),
                average_slippage_pct=0.0,
                days_evaluated=0,
                recommendation="INSUFFICIENT_DATA: Shadow trading has not accumulated daily snapshots.",
            )

        tracking_errors = [s.tracking_error for s in snapshots]
        current_te = tracking_errors[-1] if tracking_errors else 0.0
        max_allowed_te = round(2.0 * backtest_volatility, 4)

        avg_slippage = 0.0
        if trades:
            avg_slippage = float(np.mean([t.slippage_pct for t in trades]))

        has_drift_flag = any(s.is_drift_detected for s in snapshots)
        te_breached = current_te > max_allowed_te
        slippage_breached = avg_slippage > 0.015

        is_drift = has_drift_flag or te_breached or slippage_breached

        if is_drift:
            rec = f"DRIFT_ALERT: Tracking error ({current_te:.4f}) or slippage ({avg_slippage:.2%}) exceeded 2-sigma threshold ({max_allowed_te:.4f}). Review execution latency and alpha decay."
        else:
            rec = f"HEALTHY: Shadow model closely tracking backtest expectations (TE: {current_te:.4f} <= {max_allowed_te:.4f}). Safe for promotion."

        return ModelDriftReport(
            profile_id=profile_id,
            is_drift_detected=is_drift,
            current_tracking_error=round(current_te, 4),
            max_tracking_error_threshold=max_allowed_te,
            average_slippage_pct=round(avg_slippage, 4),
            days_evaluated=len(snapshots),
            recommendation=rec,
        )

    def run_shadow_cycle(
        self, current_date: date | None = None
    ) -> list[ShadowSnapshot]:
        """
        Executes daily shadow portfolio valuation across all STAGED strategy profiles.
        """
        eval_date = current_date or date.today()
        staged_profiles = self.profile_repo.list_profiles(
            status=StrategyProfileStatus.STAGED
        )
        new_snapshots = []

        for profile in staged_profiles:
            try:
                prev_snaps = self.shadow_repo.get_snapshots(profile.id, limit=30)
                prev_val = (
                    prev_snaps[-1].portfolio_value
                    if prev_snaps
                    else Decimal("100000.0")
                )
                prev_cash = (
                    prev_snaps[-1].cash_balance
                    if prev_snaps
                    else Decimal("100000.0")
                )

                holdings = (
                    self.shadow_repo.get_shadow_holdings(profile.id)
                    if hasattr(self.shadow_repo, "get_shadow_holdings")
                    else []
                )

                holdings_val = Decimal("0.0")
                for h in holdings:
                    price: float | None = None
                    if hasattr(self.market_service, "get_fund_price"):
                        try:
                            price = self.market_service.get_fund_price(h.asset_code)
                        except Exception:
                            price = None
                    if price is None and hasattr(self.market_service, "get_price"):
                        try:
                            price = self.market_service.get_price(h.asset_code)
                        except Exception:
                            price = None

                    effective_price = (
                        Decimal(str(price))
                        if (price is not None and price > 0)
                        else h.cost_basis
                    )
                    holdings_val += h.quantity * effective_price

                if not prev_snaps:
                    initial_cost = sum(h.quantity * h.cost_basis for h in holdings)
                    cash_bal = max(Decimal("0.0"), Decimal("100000.0") - initial_cost)
                    curr_val = cash_bal + holdings_val
                    daily_ret = 0.0
                else:
                    cash_bal = prev_cash
                    curr_val = cash_bal + holdings_val
                    daily_ret = (
                        float((curr_val - prev_val) / prev_val)
                        if prev_val > Decimal("0")
                        else 0.0
                    )

                # Dynamic tracking error against baseline_daily_returns
                te = 0.0
                baseline_returns = profile.baseline_daily_returns or []
                recent_returns = [s.daily_return for s in prev_snaps] + [daily_ret]
                min_len = min(len(recent_returns), len(baseline_returns))
                if min_len >= 2:
                    diffs = [
                        recent_returns[-(min_len - i)]
                        - baseline_returns[-(min_len - i)]
                        for i in range(min_len)
                    ]
                    mean_d = sum(diffs) / min_len
                    var_d = sum((d - mean_d) ** 2 for d in diffs) / (min_len - 1)
                    te = float(np.sqrt(max(0.0, var_d)))
                elif len(recent_returns) >= 2:
                    te = float(np.std(recent_returns, ddof=1))

                drift_rep = self.evaluate_tracking_drift(
                    profile.id,
                    backtest_volatility=float(profile.cliff_risk or 0.02),
                )
                snap = ShadowSnapshot(
                    id=f"snap_{profile.id}_{eval_date.isoformat()}",
                    profile_id=profile.id,
                    snapshot_date=eval_date,
                    portfolio_value=curr_val.quantize(Decimal("0.01")),
                    cash_balance=cash_bal.quantize(Decimal("0.01")),
                    daily_return=round(daily_ret, 6),
                    tracking_error=round(te, 6),
                    is_drift_detected=drift_rep.is_drift_detected,
                )
                self.shadow_repo.save_snapshot(snap)
                new_snapshots.append(snap)
            except Exception as e:
                logger.error(f"Failed shadow evaluation for profile {profile.id}: {e}")

        return new_snapshots
