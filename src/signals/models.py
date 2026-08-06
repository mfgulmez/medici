from dataclasses import dataclass
from decimal import Decimal
from typing import List

from src.core.models import PricePoint, AssetType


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
    price_history: List[PricePoint] = None
    policy_rate: Decimal = Decimal("50.0")
    inflation_rate: float = 0.35  # e.g., 0.35
    asset_type: AssetType = AssetType.EQUITY
    portfolio_drawdown: float = (
        0.0  # Current portfolio max drawdown as decimal (0.15 = 15%)
    )

    def __post_init__(self):
        if self.price_history is None:
            self.price_history = []
