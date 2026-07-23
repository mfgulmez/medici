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
    cost_basis: Decimal
    price_history: List[PricePoint]  # recent price history
    policy_rate: Decimal
    inflation_rate: float  # e.g., 0.32
    asset_type: AssetType = AssetType.EQUITY
