from typing import Protocol

from src.core.models import Signal
from src.signals.models import SignalContext


class IRule(Protocol):
    """
    Protocol for signal generation rules.
    Any class implementing this protocol must provide an evaluate method.
    """

    suppress_on_high_volatility: bool = False

    def evaluate(self, ctx: SignalContext) -> Signal | None: ...
