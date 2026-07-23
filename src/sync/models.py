from __future__ import annotations
from dataclasses import dataclass, field
from decimal import Decimal
from datetime import datetime
from src.core.models import AssetType, TradeAction

@dataclass
class ParsedHolding:
    asset_code: str
    asset_type: AssetType
    quantity: Decimal
    cost_basis: Decimal
    current_nav: Decimal

@dataclass
class ParsedTrade:
    asset_code: str
    asset_type: AssetType
    action: TradeAction
    quantity: Decimal
    price: Decimal
    date: datetime
    notes: str = ''

@dataclass
class ParsedPortfolio:
    holdings: list[ParsedHolding]
    cash_balance: Decimal
    statement_date: datetime

@dataclass
class ReconciliationReport:
    new_holdings: list[ParsedHolding] = field(default_factory=list)
    closed_holdings: list[str] = field(default_factory=list) # list of asset codes
    quantity_diffs: list[dict] = field(default_factory=list)  # [{'asset_code': str, 'parsed': Decimal, 'local': Decimal, 'diff': Decimal}]
    cost_basis_diffs: list[dict] = field(default_factory=list) # [{'asset_code': str, 'parsed': Decimal, 'local': Decimal, 'diff': Decimal}]
    cash_diff: Decimal = Decimal('0')                          # parsed_cash - local_cash
    unmatched_trades: list[ParsedTrade] = field(default_factory=list)

@dataclass
class SyncResult:
    status: str
    timestamp: datetime
    report: ReconciliationReport
    errors: list[str] = field(default_factory=list)

@dataclass
class SyncLog:
    source: str
    status: str
    started_at: datetime
    completed_at: datetime | None = None
    summary: str = ''
    error_detail: str = ''
    id: int | None = None

@dataclass
class PendingTrade:
    id: str
    asset_code: str
    asset_type: AssetType
    action: TradeAction
    quantity: Decimal
    price: Decimal
    date: datetime
    source: str
    status: str = 'pending'
    created_at: datetime | None = None
