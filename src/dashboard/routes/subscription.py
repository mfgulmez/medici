from __future__ import annotations

import logging
from datetime import datetime, timedelta
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from src.core.entitlements import (
    TIER_ENTITLEMENTS,
    EntitlementManager,
    get_current_user_from_request,
)
from src.core.models import SubscriptionStatus, User, UserTier
from src.dashboard.deps import get_storage

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/subscription", tags=["Subscription"])

VALID_PROMO_CODES = {
    "BETA_PRO_2026": 90,
    "MEDICI_PRO": 30,
    "QUANT_EARLY_ACCESS": 180,
}


class UpgradeRequest(BaseModel):
    plan: str = "pro"
    interval: str = "monthly"


class RedeemRequest(BaseModel):
    voucher_code: str


@router.get("/status")
def get_subscription_status(
    request: Request,
    storage: Any = Depends(get_storage),
) -> dict[str, Any]:
    """Returns the user's active tier, remaining days in trial/period, and quota consumption."""
    manager = EntitlementManager(storage)
    user: User = get_current_user_from_request(request)

    # Check if user exists in DB; if not, query or use user object
    db_user = storage.get_user_by_id(user.id) if user.id else None
    active_user = db_user or user

    effective_tier = manager.get_effective_tier(active_user)
    entitlements = TIER_ENTITLEMENTS.get(
        effective_tier, TIER_ENTITLEMENTS[UserTier.FREE]
    )

    now = datetime.now()
    trial_days_left = 0
    if active_user.trial_ends_at and active_user.trial_ends_at > now:
        trial_days_left = (active_user.trial_ends_at - now).days + 1

    period_days_left = 0
    if active_user.current_period_ends_at and active_user.current_period_ends_at > now:
        period_days_left = (active_user.current_period_ends_at - now).days + 1

    today_str = datetime.now().strftime("%Y-%m-%d")
    daily_backtests_used = storage.get_daily_quota_count(
        active_user.id, "daily_backtests", today_str
    )

    return {
        "status": "ok",
        "tier": effective_tier.value,
        "tier_name": entitlements.name,
        "subscription_status": active_user.subscription_status.value,
        "trial_days_left": trial_days_left,
        "period_days_left": period_days_left,
        "trial_ends_at": active_user.trial_ends_at.isoformat()
        if active_user.trial_ends_at
        else None,
        "current_period_ends_at": active_user.current_period_ends_at.isoformat()
        if active_user.current_period_ends_at
        else None,
        "quotas": {
            "daily_backtests": {
                "used": daily_backtests_used,
                "limit": entitlements.daily_backtest_quota,
                "remaining": max(
                    0, entitlements.daily_backtest_quota - daily_backtests_used
                ),
            },
            "max_portfolios": entitlements.max_portfolios,
            "max_holdings_per_portfolio": entitlements.max_holdings_per_portfolio,
        },
        "features": list(entitlements.features),
    }


@router.get("/plans")
def get_plans() -> dict[str, Any]:
    """Returns plan descriptions, feature matrix, and pricing."""
    return {
        "status": "ok",
        "plans": [
            {
                "id": "free",
                "name": "Explorer",
                "price": 0,
                "currency": "TRY",
                "description": "Essential portfolio tracking and standard technical indicators.",
                "features": [
                    "1 Portfolio with up to 10 holdings",
                    "Core technical indicators (SMA, RSI, MACD, BB)",
                    "Max 5 backtest runs per day",
                    "2-year historical lookback window",
                    "Manual statement upload (.xlsx, .csv, .pdf)",
                ],
                "badge": "Current" if False else None,
                "is_popular": False,
            },
            {
                "id": "pro",
                "name": "Quant Trader",
                "price": 999,
                "currency": "TRY",
                "interval": "month",
                "description": "Institutional-grade quant engine with Bayesian optimization and AI disclosures.",
                "features": [
                    "Up to 5 Portfolios with unlimited holdings",
                    "Advanced Regime Detector & IPO Scoring",
                    "KAP LLM Deep Sentiment Analyzer",
                    "50 backtest runs per day with 20+ year history",
                    "Walk-Forward Analysis & Bayesian (Optuna) Optimizer",
                    "Monte Carlo stress testing & Trade CSV export",
                    "Automated IMAP statement sync & Webhook alerts",
                ],
                "trial_days": 14,
                "is_popular": True,
            },
        ],
    }


@router.post("/upgrade")
def mock_upgrade(
    req: UpgradeRequest,
    request: Request,
    storage: Any = Depends(get_storage),
) -> dict[str, Any]:
    """Simulates plan upgrade in mock mode."""
    user: User = get_current_user_from_request(request)

    future_period = datetime.now() + timedelta(
        days=365 if req.interval == "yearly" else 30
    )

    # If user exists in DB, update their subscription; otherwise create them
    db_user = storage.get_user_by_id(user.id)
    if not db_user:
        user.tier = UserTier.PRO
        user.subscription_status = SubscriptionStatus.ACTIVE
        user.current_period_ends_at = future_period
        storage.create_user(user)
    else:
        storage.update_user_subscription(
            user.id,
            tier=UserTier.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_ends_at=future_period,
        )

    return {
        "status": "ok",
        "message": "Pro subscription activated successfully.",
        "tier": "pro",
        "current_period_ends_at": future_period.isoformat(),
    }


@router.post("/cancel")
def mock_cancel(
    request: Request,
    storage: Any = Depends(get_storage),
) -> dict[str, Any]:
    """Cancels active subscription (reverts to Free at period end)."""
    user: User = get_current_user_from_request(request)
    db_user = storage.get_user_by_id(user.id)

    if db_user:
        storage.update_user_subscription(
            user.id,
            tier=db_user.tier,
            status=SubscriptionStatus.CANCELED,
            trial_ends_at=db_user.trial_ends_at,
            current_period_ends_at=db_user.current_period_ends_at,
        )

    return {
        "status": "ok",
        "message": "Subscription cancelled. You will retain Pro access until your current billing period ends.",
    }


@router.post("/redeem")
def redeem_voucher(
    req: RedeemRequest,
    request: Request,
    storage: Any = Depends(get_storage),
) -> dict[str, Any]:
    """Redeems promo/beta voucher code."""
    cleaned_code = req.voucher_code.strip().upper()
    if cleaned_code not in VALID_PROMO_CODES:
        raise HTTPException(
            status_code=400,
            detail="Geçersiz veya süresi dolmuş promosyon kodu.",
        )

    granted_days = VALID_PROMO_CODES[cleaned_code]
    user: User = get_current_user_from_request(request)
    future_period = datetime.now() + timedelta(days=granted_days)

    db_user = storage.get_user_by_id(user.id)
    if not db_user:
        user.tier = UserTier.PRO
        user.subscription_status = SubscriptionStatus.ACTIVE
        user.current_period_ends_at = future_period
        storage.create_user(user)
    else:
        storage.update_user_subscription(
            user.id,
            tier=UserTier.PRO,
            status=SubscriptionStatus.ACTIVE,
            current_period_ends_at=future_period,
        )

    return {
        "status": "ok",
        "message": f"Kupon başarıyla uygulandı! {granted_days} günlük Pro erişimi hesabınıza tanımlandı.",
        "tier": "pro",
        "days_granted": granted_days,
        "current_period_ends_at": future_period.isoformat(),
    }
