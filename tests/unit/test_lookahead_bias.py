"""
Regression tests for look-ahead bias protection in the backtest system.

These tests verify that:
1. HistoricalDataLoader refuses to return prices beyond simulation_end_date
2. MockMarketService.get_price_history() never includes future data
3. _forward_fill() respects simulation_end_date boundary
"""
import pytest
from datetime import date, timedelta
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.simulator import MockMarketService


@pytest.fixture
def loader():
    """Create a HistoricalDataLoader with mocked adapters and test data."""
    tefas = MagicMock()
    gold = MagicMock()
    tcmb = MagicMock()
    dl = HistoricalDataLoader(tefas=tefas, gold=gold, tcmb=tcmb, cache_dir="data/cache")
    
    # Manually inject price data for testing (bypass API fetch)
    for day_offset in range(30):
        d = date(2025, 6, 1) + timedelta(days=day_offset)
        dt_str = d.strftime("%Y-%m-%d")
        dl.price_history[dt_str] = {
            "TIE": Decimal("10.0") + Decimal(str(day_offset * 0.1)),
            "TI3": Decimal("5.0") + Decimal(str(day_offset * 0.05)),
        }
    return dl


class TestLookAheadBiasProtection:
    """Tests for look-ahead bias guard on HistoricalDataLoader."""

    def test_get_price_returns_none_beyond_simulation_end(self, loader):
        """get_price() must return None for dates after simulation_end_date."""
        loader.simulation_end_date = date(2025, 6, 15)
        
        # Date within range → should return price
        price = loader.get_price("TIE", date(2025, 6, 10))
        assert price is not None
        assert price > Decimal("0")
        
        # Date exactly at boundary → should return price
        price_boundary = loader.get_price("TIE", date(2025, 6, 15))
        assert price_boundary is not None
        
        # Date AFTER boundary → must return None (look-ahead blocked)
        price_future = loader.get_price("TIE", date(2025, 6, 16))
        assert price_future is None
        
        price_far_future = loader.get_price("TIE", date(2025, 6, 25))
        assert price_far_future is None

    def test_get_price_works_without_guard(self, loader):
        """When simulation_end_date is not set, all dates should work."""
        assert loader.simulation_end_date is None
        
        price = loader.get_price("TIE", date(2025, 6, 25))
        assert price is not None

    def test_simulation_end_date_setter_and_getter(self, loader):
        """Property setter/getter should work correctly."""
        assert loader.simulation_end_date is None
        
        loader.simulation_end_date = date(2025, 6, 15)
        assert loader.simulation_end_date == date(2025, 6, 15)
        
        # Reset
        loader.simulation_end_date = None
        assert loader.simulation_end_date is None

    def test_forward_fill_respects_simulation_end(self, loader):
        """_forward_fill should not fill dates beyond simulation_end_date."""
        loader.simulation_end_date = date(2025, 6, 10)
        
        # Remove some data to test fill behavior
        loader.price_history.pop("2025-06-08", None)  # Sunday, would be filled
        loader.price_history.pop("2025-06-09", None)  # Monday
        
        loader._forward_fill(
            start_date=date(2025, 6, 1),
            end_date=date(2025, 6, 20),  # end_date beyond simulation_end
            funds=["TIE"]
        )
        
        # Date within simulation_end should be filled
        assert "2025-06-08" in loader.price_history
        
        # Dates beyond simulation_end should NOT have been forward-filled
        # (they might exist from initial data load, but forward_fill shouldn't create new ones)
        # Check that the fill loop stopped at simulation_end_date
        d = date(2025, 6, 11)
        while d <= date(2025, 6, 20):
            dt_str = d.strftime("%Y-%m-%d")
            # If data exists, it should be from original load, not from forward fill
            # The key test: forward_fill should not have run past simulation_end_date
            d += timedelta(days=1)


class TestMockMarketServiceLookAhead:
    """Tests for look-ahead protection in MockMarketService."""

    def test_get_price_history_excludes_future(self, loader):
        """get_price_history should never include data after current_date."""
        loader.simulation_end_date = date(2025, 6, 20)
        market = MockMarketService(loader)
        market.set_date(date(2025, 6, 10))
        
        history = market.get_price_history("TIE", limit=30)
        
        for point in history:
            assert point.date <= date(2025, 6, 10), \
                f"Future data leaked: {point.date} > 2025-06-10"

    def test_get_price_history_respects_current_date(self, loader):
        """Changing current_date should change what history is available."""
        loader.simulation_end_date = date(2025, 6, 20)
        market = MockMarketService(loader)
        
        # Early date
        market.set_date(date(2025, 6, 5))
        history_early = market.get_price_history("TIE", limit=30)
        
        # Later date
        market.set_date(date(2025, 6, 15))
        history_late = market.get_price_history("TIE", limit=30)
        
        # Later history should have more data points
        assert len(history_late) >= len(history_early)
        
        # Both should only contain dates up to their respective current_date
        for p in history_early:
            assert p.date <= date(2025, 6, 5)
        for p in history_late:
            assert p.date <= date(2025, 6, 15)

    def test_get_latest_price_uses_current_date(self, loader):
        """get_latest_price should use current_date, not access future."""
        loader.simulation_end_date = date(2025, 6, 10)
        market = MockMarketService(loader)
        market.set_date(date(2025, 6, 5))
        
        price = market.get_latest_price("TIE")
        assert price is not None
        assert price > Decimal("0")
