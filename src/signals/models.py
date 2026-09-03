from collections.abc import Callable
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from src.core.models import AssetType, PricePoint


@dataclass
class IndicatorResult:
    name: str
    value: float
    interpretation: str  # 'BULLISH', 'BEARISH', 'NEUTRAL'


@dataclass
class SignalContext:
    """All market context needed for signal generation."""

    asset_code: str
    current_price: Decimal
    cost_basis: Decimal = Decimal("0.0")
    price_history: list[PricePoint] = field(default_factory=list)
    policy_rate: Decimal = Decimal("50.0")
    inflation_rate: float = 0.35  # e.g., 0.35
    asset_type: AssetType = AssetType.EQUITY
    portfolio_drawdown: float = (
        0.0  # Current portfolio max drawdown as decimal (0.15 = 15%)
    )
    _indicator_cache: dict[str, Any] = field(default_factory=dict)

    def get_cached_indicator(self, key: str, compute_fn: Callable[[], Any]) -> Any:
        """Fetch precomputed indicator for this bar or compute and memoize."""
        if key not in self._indicator_cache:
            self._indicator_cache[key] = compute_fn()
        return self._indicator_cache[key]
