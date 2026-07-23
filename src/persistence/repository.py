from decimal import Decimal
from typing import List, Dict
from datetime import datetime, timedelta

from src.core.models import Holding, Trade, Signal, PortfolioSnapshot
from src.core.ports import StoragePort

class Repository:
    """
    A convenience wrapper around StoragePort that adds common query patterns.
    """
    def __init__(self, storage: StoragePort):
        """
        Initialize the Repository.

        Args:
            storage (StoragePort): An implementation of the StoragePort.
        """
        self.storage = storage

    def get_current_portfolio(self) -> List[Holding]:
        """
        Get all current holdings.
        
        Returns:
            List[Holding]: The list of current asset holdings.
        """
        return self.storage.get_holdings()

    def get_trade_history(self, limit: int = 50) -> List[Trade]:
        """
        Get recent trades.
        
        Args:
            limit (int): Maximum number of trades to retrieve.

        Returns:
            List[Trade]: The most recent trades up to the specified limit.
        """
        trades = self.storage.get_trades()
        # Sort trades by date descending
        sorted_trades = sorted(trades, key=lambda x: x.date, reverse=True)
        return sorted_trades[:limit]

    def get_latest_prices(self, asset_codes: List[str]) -> Dict[str, Decimal]:
        """
        Get most recent price for each given asset code.
        
        Args:
            asset_codes (List[str]): List of asset codes.

        Returns:
            Dict[str, Decimal]: A dictionary mapping asset codes to their latest prices.
        """
        prices = {}
        for code in asset_codes:
            # Assumes the storage adapter provides get_latest_price method
            if hasattr(self.storage, 'get_latest_price'):
                price = self.storage.get_latest_price(code)
                if price is not None:
                    prices[code] = price
        return prices

    def get_active_signals(self) -> List[Signal]:
        """
        Get active signals only.
        
        Returns:
            List[Signal]: List of active trading signals.
        """
        signals = self.storage.get_signals()
        # Filter for active signals. If is_active is missing from the domain model, 
        # assume all returned signals are active or use a hasattr check.
        return [s for s in signals if getattr(s, 'is_active', True)]

    def get_portfolio_value_history(self, days: int = 30) -> List[PortfolioSnapshot]:
        """
        Get snapshots for charting over the specified number of recent days.
        
        Args:
            days (int): Number of days of history to include.

        Returns:
            List[PortfolioSnapshot]: List of portfolio snapshots within the given timeframe.
        """
        snapshots = self.storage.get_portfolio_snapshots()
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Filter snapshots within the recent days and sort them chronologically
        recent_snapshots = [s for s in snapshots if s.timestamp.replace(tzinfo=None) >= cutoff_date]
        return sorted(recent_snapshots, key=lambda x: x.timestamp)
