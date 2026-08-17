from dataclasses import dataclass, field
from decimal import Decimal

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
