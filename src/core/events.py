from enum import Enum
from typing import Any, Dict, Optional
from datetime import datetime


class EventType(Enum):
    MARKET = "MARKET"
    SIGNAL = "SIGNAL"
    ORDER = "ORDER"
    FILL = "FILL"


class Event:
    """
    Base class for all events in the event-driven architecture.
    """

    @property
    def type(self) -> EventType:
        raise NotImplementedError("Event type must be implemented by subclasses")


class MarketEvent(Event):
    """
    Handles the event of receiving a new market data update (tick/bar).
    """

    def __init__(
        self,
        date: datetime,
        asset_code: str,
        price: float,
        extra_data: Optional[Dict[str, Any]] = None,
    ):
        self._type = EventType.MARKET
        self.date = date
        self.asset_code = asset_code
        self.price = price
        self.extra_data = extra_data or {}

    @property
    def type(self) -> EventType:
        return self._type


class SignalEvent(Event):
    """
    Handles the event of sending a Signal from a Strategy.
    """

    def __init__(
        self, asset_code: str, date: datetime, action: str, strength: float = 1.0
    ):
        self._type = EventType.SIGNAL
        self.asset_code = asset_code
        self.date = date
        self.action = action  # 'BUY', 'SELL', 'HOLD'
        self.strength = strength  # Confidence level 0.0 to 1.0

    @property
    def type(self) -> EventType:
        return self._type


class OrderEvent(Event):
    """
    Handles the event of sending an Order to an execution system.
    """

    def __init__(
        self,
        asset_code: str,
        asset_type: str,
        action: str,
        quantity: float,
        order_type: str = "MARKET",
        limit_price: Optional[float] = None,
        stop_price: Optional[float] = None,
    ):
        self._type = EventType.ORDER
        self.asset_code = asset_code
        self.asset_type = asset_type
        self.action = action  # 'BUY' or 'SELL'
        self.quantity = quantity
        self.order_type = order_type
        self.limit_price = limit_price
        self.stop_price = stop_price

    @property
    def type(self) -> EventType:
        return self._type


class FillEvent(Event):
    """
    Encapsulates the notion of a Filled Order, as returned from a brokerage.
    """

    def __init__(
        self,
        date: datetime,
        asset_code: str,
        action: str,
        quantity: float,
        price: float,
        commission: float = 0.0,
    ):
        self._type = EventType.FILL
        self.date = date
        self.asset_code = asset_code
        self.action = action
        self.quantity = quantity
        self.price = price
        self.commission = commission

    @property
    def type(self) -> EventType:
        return self._type
