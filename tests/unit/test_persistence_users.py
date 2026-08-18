from datetime import datetime, timedelta

import pytest

from src.core.models import SubscriptionStatus, User, UserTier
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter


@pytest.fixture

def storage(tmp_path):
    db_file = str(tmp_path / "test_medici.db")
    return SQLiteAdapter(db_file)


def test_create_and_get_user(storage):
    now = datetime.now()
    user = User(
        id="usr_test_123",
        email="trader@quant.com",
        password_hash="hashed_pw_secret",
        name="Quant Trader",
        tier=UserTier.PRO,
        subscription_status=SubscriptionStatus.TRIALING,
        trial_ends_at=now + timedelta(days=14),
        created_at=now,
        updated_at=now,
    )
    storage.create_user(user)

    fetched_by_id = storage.get_user_by_id("usr_test_123")
    assert fetched_by_id is not None
    assert fetched_by_id.email == "trader@quant.com"
    assert fetched_by_id.name == "Quant Trader"
    assert fetched_by_id.tier == UserTier.PRO
    assert fetched_by_id.subscription_status == SubscriptionStatus.TRIALING

    fetched_by_email = storage.get_user_by_email("TRADER@QUANT.COM")
    assert fetched_by_email is not None
    assert fetched_by_email.id == "usr_test_123"


def test_update_user_subscription(storage):
    user = User(
        id="usr_sub_123",
        email="sub@quant.com",
        password_hash="hashed",
        name="Sub User",
        tier=UserTier.FREE,
        subscription_status=SubscriptionStatus.EXPIRED,
    )
    storage.create_user(user)

    future = datetime.now() + timedelta(days=30)
    updated = storage.update_user_subscription(
        "usr_sub_123",
        tier=UserTier.PRO,
        status=SubscriptionStatus.ACTIVE,
        current_period_ends_at=future,
    )
    assert updated is True

    fetched = storage.get_user_by_id("usr_sub_123")
    assert fetched.tier == UserTier.PRO
    assert fetched.subscription_status == SubscriptionStatus.ACTIVE
    assert fetched.current_period_ends_at is not None


def test_daily_quota_tracking(storage):
    user = User(
        id="usr_quota_123",
        email="quota@quant.com",
        password_hash="hashed",
        name="Quota User",
    )
    storage.create_user(user)

    user_id = "usr_quota_123"
    quota_key = "daily_backtests"
    today = "2026-08-17"

    assert storage.get_daily_quota_count(user_id, quota_key, today) == 0

    count1 = storage.increment_daily_quota(user_id, quota_key, today, 1)
    assert count1 == 1
    assert storage.get_daily_quota_count(user_id, quota_key, today) == 1


    count2 = storage.increment_daily_quota(user_id, quota_key, today, 2)
    assert count2 == 3
    assert storage.get_daily_quota_count(user_id, quota_key, today) == 3
