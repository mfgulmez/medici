from datetime import date

import pytest

from src.backtest.models import BacktestConfig


@pytest.mark.unit

def test_backtest_config_universe_rotation_fields():
    cfg = BacktestConfig(
        start_date=date(2025, 1, 1),
        end_date=date(2025, 12, 31),
        enable_universe_rotation=True,
        rotation_frequency="monthly",
        rotation_metric="momentum",
        rotation_top_k=3,
        candidate_pool=["MAC", "TCD", "TIE", "TTE", "YAS", "HKH"],
    )
    assert cfg.enable_universe_rotation is True
    assert cfg.rotation_frequency == "monthly"
    assert cfg.rotation_top_k == 3
    assert len(cfg.candidate_pool) == 6
