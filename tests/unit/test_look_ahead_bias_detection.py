from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader


def test_simulation_end_date_blocks_future_prices(tmp_path):
    loader = HistoricalDataLoader(
        tefas=MagicMock(),
        gold=MagicMock(),
        tcmb=MagicMock(),
        cache_dir=str(tmp_path),
    )

    # Populate price history for Jan 1 to Jan 5
    loader.price_history["2026-01-01"] = {"THYAO": Decimal("100.00")}
    loader.price_history["2026-01-02"] = {"THYAO": Decimal("105.00")}
    loader.price_history["2026-01-03"] = {"THYAO": Decimal("110.00")}

    # Lock simulation date to Jan 2
    loader.simulation_end_date = date(2026, 1, 2)

    # Jan 1 and Jan 2 accessible
    assert loader.get_price("THYAO", date(2026, 1, 1)) == Decimal("100.00")
    assert loader.get_price("THYAO", date(2026, 1, 2)) == Decimal("105.00")

    # Jan 3 is in future -> must return None (blocked)
    assert loader.get_price("THYAO", date(2026, 1, 3)) is None
