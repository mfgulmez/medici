from __future__ import annotations

import typing
from datetime import date, datetime
from decimal import Decimal
from typing import Protocol

from .models import (
    AssetTaxonomy,
    Holding,
    KAPDisclosure,
    ModelPortfolio,
    Order,
    OrderResult,
    PortfolioSnapshot,
    PriceAnomalyRecord,
    PricePoint,
    PriceSnapshot,
    Signal,
    SubscriptionStatus,
    Trade,
    User,
    UserTier,
)


class FundDataPort(Protocol):
    """Port for mutual fund data."""

    def get_fund_price(self, fund_code: str, date: date | None = None) -> Decimal: ...
    def get_fund_history(
        self, fund_code: str, start_date: date, end_date: date
    ) -> list[PricePoint]: ...
    def get_all_fund_prices(self, date: date | None = None) -> dict[str, Decimal]: ...


class FXDataPort(Protocol):
    """Port for exchange rates and macroeconomic policy rates."""

    def get_exchange_rate(self, currency: str) -> Decimal: ...
    def get_exchange_rate_history(
        self, currency: str, start_date: date, end_date: date
    ) -> list[PricePoint]: ...
    def get_policy_rate(self) -> Decimal: ...
    def get_all_exchange_rates(
        self, date: date | None = None
    ) -> dict[str, Decimal]: ...

    _xml_cache: typing.Any


class GoldDataPort(Protocol):
    """Port for gold price data."""

    def get_gold_price(self) -> Decimal: ...
    def get_gold_history(
        self, start_date: date, end_date: date
    ) -> list[PricePoint]: ...


class EquityDataPort(Protocol):
    """Port for BIST stock data."""

    def get_stock_price(self, symbol: str) -> Decimal: ...
    def get_stock_history(
        self, symbol: str, start_date: date, end_date: date
    ) -> list[PricePoint]: ...


class IPODataPort(Protocol):
    """Port for IPO data."""

    def get_active_ipos(self) -> list[dict[typing.Any, typing.Any]]: ...
    def get_ipo_price(self, asset_code: str) -> Decimal: ...


class MarketDataPort(
    FundDataPort,
    FXDataPort,
    GoldDataPort,
    EquityDataPort,
    IPODataPort,
    Protocol,
):
    """Aggregate port for fetching all market data."""

    gold: typing.Any
    tefas: typing.Any
    ipo: typing.Any
    bist: typing.Any
    tcmb: typing.Any


class TradeStoragePort(Protocol):
    """Port for persisting trades."""

    def save_trade(self, trade: Trade) -> None: ...
    def get_trades(self, limit: int | None = None) -> list[Trade]: ...
    def save_pending_trade(self, trade: typing.Any) -> None: ...
    def get_pending_trades(
        self, include_rejected: bool = False
    ) -> list[typing.Any]: ...
    def update_pending_trade_status(self, trade_id: str, status: str) -> None: ...


class HoldingStoragePort(Protocol):
    """Port for persisting holdings."""

    def save_holding(self, holding: Holding) -> None: ...
    def get_holdings(self) -> list[Holding]: ...
    def get_holding(self, asset_code: str) -> Holding | None: ...
    def delete_holding(self, asset_code: str) -> None: ...


class PriceStoragePort(Protocol):
    """Port for persisting prices."""

    def save_price_snapshot(self, snapshot: PriceSnapshot) -> None: ...
    def get_price_history(
        self, asset_code: str, start: date, end: date
    ) -> list[PriceSnapshot]: ...
    def get_latest_price(self, asset_code: str) -> Decimal | None: ...
    def get_latest_prices(self, asset_codes: list[str]) -> dict[str, Decimal]: ...


class SignalStoragePort(Protocol):
    """Port for persisting signals."""

    def save_signal(self, signal: Signal) -> None: ...
    def get_signals(self, active_only: bool = True) -> list[Signal]: ...
    def get_signal(self, signal_id: str) -> Signal | None: ...
    def delete_signal(self, signal_id: str) -> None: ...
    def deactivate_signals_for_asset(self, asset_code: str) -> None: ...
    def deactivate_active_signals_by_taxonomy(
        self, taxonomy: AssetTaxonomy, exempt_profile_id: str | None = None
    ) -> int: ...
    def get_latest_signal_date(
        self, asset_code: str, action: str
    ) -> datetime | None: ...


class PortfolioStoragePort(Protocol):
    """Port for persisting portfolio snapshots."""

    def save_portfolio_snapshot(self, snapshot: PortfolioSnapshot) -> None: ...
    def get_portfolio_snapshots(
        self, start: date | None = None, end: date | None = None
    ) -> list[PortfolioSnapshot]: ...


class CashStoragePort(Protocol):
    """Port for persisting cash balances."""

    def get_cash_balance(self) -> Decimal: ...
    def set_cash_balance(self, amount: Decimal) -> None: ...
    def get_pending_cash(self) -> Decimal: ...


class KAPStoragePort(Protocol):
    """Port for persisting KAP disclosures."""

    def save_kap_disclosure(self, disc: KAPDisclosure) -> None: ...
    def get_kap_disclosures(self, limit: int = 50) -> list[KAPDisclosure]: ...
    def get_last_disclosure_index(self) -> int: ...
    def has_kap_disclosure(self, disclosure_index: int) -> bool: ...


class SettlementStoragePort(Protocol):
    """Port for persisting pending settlements."""

    def save_pending_settlement(
        self,
        id: str,
        trade_id: str,
        asset_code: str,
        action: str,
        amount: Decimal,
        settlement_date: str,
    ) -> None: ...
    def get_pending_settlements(self) -> list[dict[typing.Any, typing.Any]]: ...
    def delete_pending_settlement(self, settlement_id: str) -> None: ...
    def settle_pending_settlement(self, id: str) -> None: ...


class SyncStoragePort(Protocol):
    """Port for persisting sync logs."""

    def save_sync_log(self, log: typing.Any) -> None: ...
    def get_sync_logs(self, limit: int = 50) -> list[typing.Any]: ...


class UserStoragePort(Protocol):
    """Port for persisting users and daily quotas."""

    def create_user(self, user: User) -> User: ...
    def get_user_by_id(self, user_id: str) -> User | None: ...
    def get_user_by_email(self, email: str) -> User | None: ...
    def update_user_subscription(
        self,
        user_id: str,
        tier: UserTier,
        status: SubscriptionStatus,
        trial_ends_at: datetime | None = None,
        current_period_ends_at: datetime | None = None,
    ) -> bool: ...
    def get_daily_quota_count(
        self, user_id: str, quota_key: str, usage_date: str
    ) -> int: ...
    def increment_daily_quota(
        self, user_id: str, quota_key: str, usage_date: str, amount: int = 1
    ) -> int: ...


class PriceAnomalyStoragePort(Protocol):
    """Port for recording and querying price anomalies."""

    def save_anomalies(self, records: list[PriceAnomalyRecord]) -> None: ...
    def get_anomalies(
        self, asset_code: str | None = None, limit: int = 100
    ) -> list[PriceAnomalyRecord]: ...


class ModelPortfolioStoragePort(Protocol):
    """Port for persisting model portfolios."""

    def save_model_portfolio(self, portfolio: ModelPortfolio) -> None: ...
    def get_model_portfolio(self, portfolio_id: str) -> ModelPortfolio | None: ...
    def get_active_model_portfolio(self) -> ModelPortfolio | None: ...
    def list_model_portfolios(self) -> list[ModelPortfolio]: ...
    def activate_model_portfolio(self, portfolio_id: str) -> None: ...
    def delete_model_portfolio(self, portfolio_id: str) -> None: ...


class StoragePort(
    TradeStoragePort,
    HoldingStoragePort,
    PriceStoragePort,
    SignalStoragePort,
    PortfolioStoragePort,
    CashStoragePort,
    KAPStoragePort,
    SettlementStoragePort,
    SyncStoragePort,
    UserStoragePort,
    PriceAnomalyStoragePort,
    ModelPortfolioStoragePort,
    Protocol,
):
    """Aggregate port for backwards compatibility."""


class NotificationPort(Protocol):
    """Port for sending notifications."""

    def send_alert(self, subject: str, body: str) -> None: ...
    def send_report(self, subject: str, html_body: str) -> None: ...


class TradeExecutionPort(Protocol):
    """Port for executing trades (future use)."""

    def execute_order(self, order: Order) -> OrderResult: ...


class StatementScraperPort(Protocol):
    """Port for bank statement scraping."""

    def scrape_statements(self, days: int = 30) -> typing.Any: ...


class KAPFetcherPort(Protocol):
    """Port for KAP disclosure fetching."""

    def fetch_disclosures(self, limit: int = 50) -> list[KAPDisclosure]: ...
