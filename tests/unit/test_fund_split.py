from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.simulator import MockMarketService


def test_split_adjusted_price_continuity():
    """Verify that get_adjusted_price scales pre-split prices by split_factor."""
    loader = HistoricalDataLoader(MagicMock(), MagicMock(), MagicMock())

    # Simulate TI3 price before and after 2025-01-20 split (10000:1)
    loader.price_history["2025-01-17"] = {"TI3": Decimal("1070.0")}
    loader.price_history["2025-01-20"] = {"TI3": Decimal("0.1088")}

    # Nominal prices
    assert loader.get_price("TI3", date(2025, 1, 17)) == Decimal("1070.0")
    assert loader.get_price("TI3", date(2025, 1, 20)) == Decimal("0.1088")

    # Adjusted prices relative to post-split date 2025-01-20
    adj_p_presplit = loader.get_adjusted_price(
        "TI3", date(2025, 1, 17), relative_to=date(2025, 1, 20)
    )
    adj_p_postsplit = loader.get_adjusted_price(
        "TI3", date(2025, 1, 20), relative_to=date(2025, 1, 20)
    )

    assert adj_p_presplit == Decimal("0.1070")
    assert adj_p_postsplit == Decimal("0.1088")


def test_mock_market_get_price_history_uses_adjusted_prices():
    """Verify MockMarketService provides adjusted price history across a split date."""
    loader = HistoricalDataLoader(MagicMock(), MagicMock(), MagicMock())
    loader.price_history["2025-01-17"] = {"TI3": Decimal("1070.0")}
    loader.price_history["2025-01-20"] = {"TI3": Decimal("0.1088")}

    market = MockMarketService(loader)
    market.set_date(date(2025, 1, 20))

    history = market.get_price_history("TI3", limit=4)
    # The prices returned must all be in the ~0.10 scale without a 10,000x jump
    for p in history:
        assert p.price < Decimal("1.0"), (
            f"Price {p.price} on {p.date} was not split-adjusted"
        )
