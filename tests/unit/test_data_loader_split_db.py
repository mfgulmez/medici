from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader


@pytest.mark.unit
def test_data_loader_split_from_repository(tmp_path):
    loader = HistoricalDataLoader(
        tefas=MagicMock(),
        gold=MagicMock(),
        tcmb=MagicMock(),
        cache_dir=str(tmp_path),
    )

    # Insert raw pre-split price for TI3
    dt_presplit = date(2025, 1, 15)
    dt_str = "2025-01-15"
    loader.price_history[dt_str] = {"TI3": Decimal("100000.0")}

    # Split factor in DB is 10000.0 on 2025-01-20
    # Relative to date 2025-01-25 (post split), pre-split price should be divided by 10000 -> 10.0
    adj_p = loader.get_adjusted_price("TI3", dt_presplit, relative_to=date(2025, 1, 25))
    assert adj_p == Decimal("10.000000")
