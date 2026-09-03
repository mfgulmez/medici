from datetime import datetime, timedelta

import pytest

from src.core.entitlements import EntitlementManager
from src.core.models import SubscriptionStatus, User, UserTier
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture
def storage(tmp_path):
    db_file = str(tmp_path / "entitlements_test.db")
    return SQLiteAdapter(db_file)


def test_free_user_feature_access(storage):
    manager = EntitlementManager(storage)
    user = User(
        id="usr_free",
        email="free@quant.com",
        password_hash="x",
        name="Free User",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(user)

    assert manager.check_feature_access(user, "basic_indicators") is True
    assert manager.check_feature_access(user, "manual_sync") is True
    assert manager.check_feature_access(user, "bayesian_optimization") is False
    assert manager.check_feature_access(user, "walk_forward") is False
    assert manager.check_feature_access(user, "imap_sync") is False


def test_pro_user_feature_access(storage):
    manager = EntitlementManager(storage)
    user = User(
        id="usr_pro",
        email="pro@quant.com",
        password_hash="x",
        name="Pro User",
        tier=UserTier.PRO,
        subscription_status=SubscriptionStatus.ACTIVE,
    )
    storage.create_user(user)

    assert manager.check_feature_access(user, "bayesian_optimization") is True
    assert manager.check_feature_access(user, "walk_forward") is True
    assert manager.check_feature_access(user, "imap_sync") is True
    assert manager.check_feature_access(user, "deep_kap_sentiment") is True


def test_trial_expiry_downgrade(storage):
    manager = EntitlementManager(storage)
    past_date = datetime.now() - timedelta(days=1)
    user = User(
        id="usr_trial_expired",
        email="expired@quant.com",
        password_hash="x",
        name="Expired Trial",
        tier=UserTier.PRO,
        subscription_status=SubscriptionStatus.TRIALING,
        trial_ends_at=past_date,
    )
    storage.create_user(user)

    assert manager.get_effective_tier(user) == UserTier.FREE
    assert manager.check_feature_access(user, "bayesian_optimization") is False


def test_daily_backtest_quota_rejection(storage):
    manager = EntitlementManager(storage)
    user = User(
        id="usr_quota_test",
        email="quota@quant.com",
        password_hash="x",
        name="Quota Test",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(user)

    # Free tier has 5 daily backtest runs
    for i in range(5):
        allowed, count, limit = manager.check_and_increment_quota(
            user, "daily_backtests"
        )
        assert allowed is True
        assert count == i + 1
        assert limit == 5

    # 6th attempt is rejected
    allowed, count, limit = manager.check_and_increment_quota(user, "daily_backtests")
    assert allowed is False
    assert count == 5
    assert limit == 5
