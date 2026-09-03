from typing import Protocol

from src.core.models import AssetTaxonomy, Signal, StrategyProfile
from src.signals.models import SignalContext


class IRule(Protocol):
    """
    Protocol for signal generation rules.
    Any class implementing this protocol must provide an evaluate method.
    """

    suppress_on_high_volatility: bool = False
    is_emergency: bool = False
    priority: int = 0

    def evaluate(self, ctx: SignalContext) -> Signal | None: ...


class StrategyProfileProvider(Protocol):
    """Protocol for resolving strategy profiles dynamically by asset taxonomy."""

    def get_profile_for_taxonomy(
        self, taxonomy: AssetTaxonomy
    ) -> StrategyProfile | None: ...
