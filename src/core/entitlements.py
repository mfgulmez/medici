from collections.abc import Callable
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from fastapi import HTTPException, Request

from src.core.models import SubscriptionStatus, User, UserTier
from src.core.ports import UserStoragePort


@dataclass(frozen=True)
class TierEntitlements:
    tier: UserTier
    name: str
    max_portfolios: int
    max_holdings_per_portfolio: int
    daily_backtest_quota: int
    daily_ai_chat_quota: int
    max_backtest_history_years: int
    allowed_optimization_methods: set[str]
    features: set[str]


TIER_ENTITLEMENTS: dict[UserTier, TierEntitlements] = {
    UserTier.FREE: TierEntitlements(
        tier=UserTier.FREE,
        name="Explorer",
        max_portfolios=1,
        max_holdings_per_portfolio=10,
        daily_backtest_quota=5,
        daily_ai_chat_quota=5,
        max_backtest_history_years=2,
        allowed_optimization_methods={"grid"},
        features={
            "basic_indicators",
            "manual_sync",
            "basic_kap",
        },
    ),
    UserTier.PRO: TierEntitlements(
        tier=UserTier.PRO,
        name="Quant Trader",
        max_portfolios=5,
        max_holdings_per_portfolio=9999,
        daily_backtest_quota=50,
        daily_ai_chat_quota=100,
        max_backtest_history_years=20,
        allowed_optimization_methods={"grid", "optuna", "bayesian", "walk_forward"},
        features={
            "basic_indicators",
            "manual_sync",
            "basic_kap",
            "imap_sync",
            "regime_detection",
            "deep_kap_sentiment",
            "ipo_scoring",
            "bayesian_optimization",
            "walk_forward",
            "monte_carlo",
            "trade_csv_export",
            "webhook_alerts",
            "live_browser_sync",
            "ai_agent_chat",
        },
    ),
    UserTier.ADMIN: TierEntitlements(
        tier=UserTier.ADMIN,
        name="System Operator",
        max_portfolios=9999,
        max_holdings_per_portfolio=9999,
        daily_backtest_quota=9999,
        daily_ai_chat_quota=9999,
        max_backtest_history_years=50,
        allowed_optimization_methods={"grid", "optuna", "bayesian", "walk_forward"},
        features={
            "basic_indicators",
            "manual_sync",
            "basic_kap",
            "imap_sync",
            "regime_detection",
            "deep_kap_sentiment",
            "ipo_scoring",
            "bayesian_optimization",
            "walk_forward",
            "monte_carlo",
            "trade_csv_export",
            "webhook_alerts",
            "system_admin",
            "live_browser_sync",
            "ai_agent_chat",
        },
    ),
}


class EntitlementManager:
    """Evaluates tier capabilities, feature gates, and daily usage quotas."""

    def __init__(self, storage: UserStoragePort | None = None):
        self.storage = storage

    def get_effective_tier(self, user: User) -> UserTier:
        """Evaluates active tier, checking trial expiration."""
        now = datetime.now()
        if user.tier == UserTier.ADMIN:
            return UserTier.ADMIN

        if user.subscription_status == SubscriptionStatus.TRIALING:
            if user.trial_ends_at and user.trial_ends_at < now:
                return UserTier.FREE
            return UserTier.PRO

        if user.subscription_status == SubscriptionStatus.ACTIVE:
            if user.current_period_ends_at and user.current_period_ends_at < now:
                return UserTier.FREE
            return user.tier

        return UserTier.FREE

    def get_entitlements(self, user: User) -> TierEntitlements:
        """Retrieve entitlements for the user's active tier."""
        effective_tier = self.get_effective_tier(user)
        return TIER_ENTITLEMENTS.get(effective_tier, TIER_ENTITLEMENTS[UserTier.FREE])

    def check_feature_access(self, user: User, feature_key: str) -> bool:
        """Returns True if the user's active tier includes the feature."""
        entitlements = self.get_entitlements(user)
        return feature_key in entitlements.features

    def check_and_increment_quota(
        self, user: User, quota_key: str, cost: int = 1
    ) -> tuple[bool, int, int]:
        """
        Checks if user has remaining daily quota and increments on approval.
        Returns: (is_allowed, current_count_after_increment, max_quota_limit)
        """
        entitlements = self.get_entitlements(user)
        if quota_key == "daily_backtests":
            max_limit = entitlements.daily_backtest_quota
        elif quota_key == "daily_ai_chat":
            max_limit = entitlements.daily_ai_chat_quota
        else:
            max_limit = 9999

        today_str = date.today().isoformat()

        if not self.storage:
            return True, cost, max_limit

        current_usage = self.storage.get_daily_quota_count(
            user.id, quota_key, today_str
        )
        if current_usage + cost > max_limit:
            return False, current_usage, max_limit

        new_count = self.storage.increment_daily_quota(
            user.id, quota_key, today_str, cost
        )
        return True, new_count, max_limit


def get_current_user_from_request(request: Request) -> User:
    """Dependency helper to extract authenticated user or return default fallback."""
    user = getattr(request.state, "user", None)
    if user and isinstance(user, User):
        return user

    # Check session cookie
    token = request.cookies.get("medici_session")
    if token:
        try:
            from src.dashboard.server import _SESSION_STORE

            session = _SESSION_STORE.get(token)
            if session:
                user_id = session.get("user_id")
                storage = getattr(request.app.state, "storage", None)
                if storage and user_id:
                    db_user = storage.get_user_by_id(user_id)
                    if isinstance(db_user, User):
                        return db_user

                return User(
                    id=str(user_id or "usr_session"),
                    email=str(session.get("email", "")),
                    password_hash="",
                    name=str(session.get("name", "System Operator")),
                    tier=UserTier(session.get("tier", "admin")),
                    subscription_status=SubscriptionStatus(
                        session.get("subscription_status", "active")
                    ),
                )
        except Exception:
            pass

    # Fallback user for single-operator / development mode
    return User(
        id="usr_default_admin",
        email="operator@local",
        password_hash="",
        name="System Operator",
        tier=UserTier.ADMIN,
        subscription_status=SubscriptionStatus.ACTIVE,
    )


def require_feature(feature_key: str) -> Callable[..., Any]:
    """FastAPI route dependency that rejects access if feature is not available in user tier."""

    def _dependency(request: Request) -> None:
        storage = getattr(request.app.state, "storage", None)
        manager = EntitlementManager(storage)
        user = get_current_user_from_request(request)

        if not manager.check_feature_access(user, feature_key):
            raise HTTPException(
                status_code=403,
                detail={
                    "status": "error",
                    "code": "FEATURE_LOCKED",
                    "feature": feature_key,
                    "required_tier": "pro",
                    "message": f"Feature '{feature_key}' requires Pro subscription tier.",
                    "upgrade_url": "/billing",
                },
            )

    return _dependency


def require_quota(quota_key: str, cost: int = 1) -> Callable[..., Any]:
    """FastAPI route dependency that verifies and records daily quota usage."""

    def _dependency(request: Request) -> None:
        storage = getattr(request.app.state, "storage", None)
        manager = EntitlementManager(storage)
        user = get_current_user_from_request(request)

        allowed, current, limit = manager.check_and_increment_quota(
            user, quota_key, cost
        )
        if not allowed:
            raise HTTPException(
                status_code=429,
                detail={
                    "status": "error",
                    "code": "TIER_QUOTA_EXCEEDED",
                    "quota_key": quota_key,
                    "current_usage": current,
                    "limit": limit,
                    "message": f"Daily limit of {limit} for '{quota_key}' reached on your current tier. Upgrade to Pro for increased limits.",
                    "upgrade_url": "/billing",
                },
            )

    return _dependency
