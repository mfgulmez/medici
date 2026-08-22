import os
from datetime import date
from decimal import Decimal

import pytest

from src.core.models import CorporateAction
from src.persistence.corporate_action_repository import CorporateActionRepository


@pytest.fixture

def temp_corp_repo(tmp_path):
    db_file = os.path.join(tmp_path, "test_medici.db")
    return CorporateActionRepository(db_path=db_file)


@pytest.mark.unit
def test_corporate_action_repository_baseline_seed(temp_corp_repo):
    # Verify default seed of TI3 split
    splits = temp_corp_repo.get_actions_for_asset("TI3")
    assert len(splits) >= 1
    assert splits[0].asset_code == "TI3"
    assert splits[0].effective_date == date(2025, 1, 20)
    assert splits[0].split_factor == Decimal("10000.0")


@pytest.mark.unit
def test_corporate_action_save_and_retrieve(temp_corp_repo):
    new_action = CorporateAction(
        asset_code="THYAO",
        effective_date=date(2024, 6, 15),
        action_type="SPLIT",
        split_factor=Decimal("2.0"),
    )
    action_id = temp_corp_repo.save_action(new_action)
    assert action_id is not None

    actions = temp_corp_repo.get_actions_for_asset("THYAO")
    assert len(actions) == 1
    assert actions[0].asset_code == "THYAO"
    assert actions[0].split_factor == Decimal("2.0")

    # Verify idempotency on same action
    temp_corp_repo.save_action(new_action)
    actions_again = temp_corp_repo.get_actions_for_asset("THYAO")
    assert len(actions_again) == 1
