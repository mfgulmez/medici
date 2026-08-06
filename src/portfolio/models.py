from dataclasses import dataclass
from decimal import Decimal

from src.core.models import AssetType, TradeAction


@dataclass
class HoldingSummary:
    asset_code: str
    asset_type: AssetType
    quantity: Decimal
    cost_basis: Decimal
    current_price: Decimal
    current_value: Decimal
    pnl: Decimal
    pnl_pct: float
    weight: float  # current portfolio weight
    net_pnl: Decimal = Decimal("0")  # P&L after stopaj withholding tax
    net_pnl_pct: float = 0.0
    buy_valor_days: int = 0
    sell_valor_days: int = 0
    stopaj_rate: float = 0.0


@dataclass
class PortfolioSummary:
    total_value: Decimal
    total_cost: Decimal
    total_return: Decimal
    total_return_pct: float
    holdings: list[HoldingSummary]
    allocation: dict[str, float]  # asset_code -> weight
    cash_balance: Decimal = Decimal("0")
    pending_cash: Decimal = Decimal("0")
    net_total_return: Decimal = Decimal("0")
    net_total_return_pct: float = 0.0
    total_value_usd: Decimal = Decimal("0")
    total_return_usd: Decimal = Decimal("0")
    total_return_usd_pct: float = 0.0


@dataclass
class RebalanceOrder:
    asset_code: str
    action: TradeAction  # BUY or SELL
    amount: Decimal  # TL amount to buy/sell
    current_weight: float
    target_weight: float
    reason: str
