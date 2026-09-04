from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.universe_screener import UniverseScreener


@pytest.fixture
def mock_loader():
    loader = MagicMock()
    as_of = date(2026, 5, 1)

    # Asset A: steady uptrend (momentum ~ +50%), low volatility, low P/E (5.0 -> E/P = 0.20)
    # Asset B: moderate uptrend (momentum ~ +10%), low P/E (10.0 -> E/P = 0.10)
    # Asset C: declining (momentum ~ -30%), high P/E (40.0 -> E/P = 0.025)
    def get_price(asset: str, dt: date) -> Decimal | None:
        days_back = (as_of - dt).days
        if days_back < 0 or days_back > 100:
            return None

        # 100 days lookback: days_back goes from 100 down to 0
        progress = (100 - days_back) / 100.0
        if asset == "A":
            p = 100.0 + progress * 50.0  # 100 -> 150
        elif asset == "B":
            p = 100.0 + progress * 10.0  # 100 -> 110
        elif asset == "C":
            p = 100.0 - progress * 30.0  # 100 -> 70
        else:
            return None
        return Decimal(str(round(p, 4)))

    loader.get_price.side_effect = get_price
    return loader


@pytest.mark.unit
def test_composite_ranking_blends_factors(mock_loader):
    screener = UniverseScreener(mock_loader)
    as_of = date(2026, 5, 1)

    fundamentals = {
        "A": {"pe": 5.0},
        "B": {"pe": 10.0},
        "C": {"pe": 40.0},
    }

    ranked = screener.rank_assets(
        candidate_assets=["A", "B", "C"],
        as_of_date=as_of,
        lookback_days=90,
        metric="composite",
        top_k=3,
        min_history_days=60,
        fundamentals=fundamentals,
    )

    # Asset A dominates on Momentum, Low Vol, and Earnings Yield
    assert ranked[0] == "A"
    assert ranked[1] == "B"
    assert ranked[2] == "C"


@pytest.mark.unit
def test_composite_ranking_with_hysteresis(mock_loader):
    screener = UniverseScreener(mock_loader)
    as_of = date(2026, 5, 1)

    fundamentals = {
        "A": {"pe": 5.0},
        "B": {"pe": 10.0},
        "C": {"pe": 40.0},
    }

    # If top_k = 1, buffer_b = 1: retention cutoff = 1 + 1 = 2.
    # If B is currently held, B is rank 2 <= 2, so hysteresis retains B!
    selected = screener.select_with_hysteresis(
        candidate_assets=["A", "B", "C"],
        current_holdings=["B"],
        as_of_date=as_of,
        top_k=1,
        buffer_b=1,
        lookback_days=90,
        metric="composite",
        min_history_days=60,
        fundamentals=fundamentals,
    )
    assert selected == ["B"]
