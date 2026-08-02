import logging
from typing import Optional, List, Dict
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal
import uuid

from src.core.models import AssetType, TradeAction, Trade, PortfolioSnapshot, Holding
from src.market.service import MarketDataService
from src.portfolio.tracker import PortfolioTracker
from src.backtest.data_loader import HistoricalDataLoader

logger = logging.getLogger(__name__)

from src.core.taxonomy import TaxonomyRegistry


class MockStorage:
    def __init__(self):
        self.holdings = []
        
    def get_holdings(self):
        return self.holdings
        
    def save_holding(self, holding):
        for h in self.holdings:
            if h.asset_code == holding.asset_code:
                h.quantity = holding.quantity
                h.average_cost = holding.average_cost
                return
        self.holdings.append(holding)
        
    def delete_holding(self, asset_code):
        self.holdings = [h for h in self.holdings if h.asset_code != asset_code]
        
    def get_cash_balance(self):
        return getattr(self, "tracker", None).cash_balance if hasattr(self, "tracker") else Decimal('0')

    def save_signal(self, signal):
        if not hasattr(self, 'signals'):
            self.signals = []
        self.signals.append(signal)

    def get_latest_signal_date(self, asset_code, action):
        if not hasattr(self, 'signals') or not self.signals:
            return None
        relevant = [s for s in self.signals if s.asset_code == asset_code and s.action == action]
        if not relevant:
            return None
        return max(s.created_at for s in relevant)


class MockMarketService(MarketDataService):
    """
    A time-machine market service that returns data as of a simulated date.
    """
    def __init__(self, data_loader: HistoricalDataLoader):
        self.data_loader = data_loader
        self.current_date: date = date.today()
        
    def set_date(self, new_date: date):
        self.current_date = new_date

    def get_latest_price(self, asset_code: str) -> Decimal:
        price = self.data_loader.get_price(asset_code, self.current_date)
        if price is None:
            return Decimal("0.0")
        return price

    def get_fund_price(self, fund_code: str) -> Decimal:
        return self.get_latest_price(fund_code)
        
    def get_gold_price(self) -> Decimal:
        return self.get_latest_price("GLD")

    def get_exchange_rate(self, currency: str) -> Decimal:
        return self.get_latest_price(currency)
        
    def get_price_history(self, asset_code: str, limit: int = 30):
        from src.core.models import PricePoint

        history = []
        # Go backwards from current_date up to limit days
        for i in range(limit - 1, -1, -1):
            d = self.current_date - timedelta(days=i)
            # Explicit look-ahead guard: never return data after current_date
            if d > self.current_date:
                continue
            p = self.data_loader.get_price(asset_code, d)
            if p is not None:
                history.append(PricePoint(date=d, price=p, high=p, low=p))
        return history
        
    def fetch_market_data(self, asset_code: str, start_date: str) -> Dict:
        return {}


def _classify_asset(asset_code: str, asset_type: AssetType = None) -> AssetType:
    """Classify an asset code to its correct AssetType."""
    if asset_type is not None:
        return asset_type
    from src.core.taxonomy import TaxonomyRegistry
    return TaxonomyRegistry.classify(asset_code)

def _is_tefas_fund(asset_code: str) -> bool:
    """Check if an asset is a TEFAS fund (NAV-based, no slippage/commission)."""
    return len(asset_code) == 3 and asset_code != 'GLD'


def _add_business_days(start_date: date, days: int) -> date:
    """Add N business days to a date, skipping weekends."""
    current = start_date
    added = 0
    while added < days:
        current += timedelta(days=1)
        if current.weekday() < 5:  # Mon-Fri
            added += 1
    return current


class MockOEMS:
    """
    Simulates executing trades without sending real API requests.
    Directly updates the PortfolioTracker with slippage, commissions,
    valör settlement delays, and stopaj (withholding tax) applied.
    """
    def __init__(self, tracker: PortfolioTracker, market: MockMarketService, config):
        self.tracker = tracker
        self.market = market
        self.bist_slippage = config.bist_slippage_pct
        self.bist_comm = config.bist_commission_pct
        self.tefas_comm = config.tefas_commission_pct
        self.simulate_valor = getattr(config, 'simulate_valor', True)
        self.simulate_stopaj = getattr(config, 'simulate_stopaj', True)
        self.executed_trades: List[Trade] = []
        self.trade_records = []
        
        # Pending settlements: list of (settlement_date, amount)
        self.pending_settlements: List[Dict] = []
        
    def process_settlements(self, current_date: date):
        """Credit cash from settled trades."""
        settled = []
        for ps in self.pending_settlements:
            if current_date >= ps['settlement_date']:
                self.tracker.cash_balance += ps['amount']
                settled.append(ps)
                logger.debug(
                    f"[BACKTEST] Settlement credited: {ps['amount']:.2f} TL "
                    f"from {ps['asset_code']} sale on {ps['trade_date']}"
                )
        for s in settled:
            self.pending_settlements.remove(s)
        
    def execute_trade(
        self, 
        asset_code: str, 
        asset_type: AssetType, 
        action: TradeAction, 
        quantity: Decimal
    ) -> Trade:
        """Execute a simulated trade with realistic cost modeling."""
        from src.backtest.models import TradeRecord
        
        base_price = self.market.get_latest_price(asset_code)
        actual_asset_type = _classify_asset(asset_code, asset_type)
        is_tefas = _is_tefas_fund(asset_code)
        
        # --- Slippage ---
        # TEFAS funds: NAV-based execution, no slippage
        # BIST equities: market-order slippage applies
        if is_tefas:
            exec_price = base_price
            slippage_amount = Decimal('0')
        else:
            # Dynamic slippage: scale with order size if volume data available
            effective_slippage = self.bist_slippage
            if hasattr(self, 'dynamic_slippage') and self.dynamic_slippage:
                # sqrt(order_value / reference_volume) scaling
                order_value = float(base_price * quantity)
                ref_volume = getattr(self, 'reference_daily_volume', 1_000_000)
                if ref_volume > 0:
                    impact_factor = min(3.0, (order_value / ref_volume) ** 0.5)
                    effective_slippage = self.bist_slippage * Decimal(str(max(1.0, impact_factor)))
            
            if action == TradeAction.BUY:
                exec_price = base_price * (Decimal('1.0') + effective_slippage)
            else:
                exec_price = base_price * (Decimal('1.0') - effective_slippage)
            slippage_amount = abs(exec_price - base_price) * quantity
            
        # --- Commission ---
        # TEFAS: 0% commission
        # BIST: configurable commission
        if is_tefas:
            comm_pct = self.tefas_comm
        else:
            comm_pct = self.bist_comm
            
        gross_value = exec_price * quantity
        commission = gross_value * comm_pct
        
        trade = Trade(
            id=str(uuid.uuid4()),
            asset_code=asset_code,
            asset_type=actual_asset_type,
            action=action,
            quantity=quantity,
            price=exec_price,
            date=datetime.combine(self.market.current_date, datetime.min.time()),
            notes=f"commission={commission}, slippage={slippage_amount}"
        )
        
        if action == TradeAction.BUY:
            total_cost = gross_value + commission
            if self.tracker.cash_balance >= total_cost:
                self.tracker.cash_balance -= total_cost
                # Update holding
                existing = None
                for h in self.tracker._storage.get_holdings():
                    if h.asset_code == asset_code:
                        existing = h
                        break
                if existing:
                    new_qty = existing.quantity + quantity
                    new_cost = ((existing.cost_basis * existing.quantity) + (exec_price * quantity)) / new_qty
                    existing.quantity = new_qty
                    existing.cost_basis = new_cost
                else:
                    from src.core.models import Holding
                    self.tracker._storage.save_holding(Holding(
                        asset_code=asset_code,
                        asset_type=actual_asset_type,
                        quantity=quantity,
                        cost_basis=exec_price,
                        purchase_date=datetime.now(timezone.utc)
                    ))
                self.executed_trades.append(trade)
                self.trade_records.append(TradeRecord(
                    asset_code=asset_code,
                    action=action.value if hasattr(action, 'value') else str(action),
                    quantity=quantity,
                    execution_price=exec_price,
                    base_price=base_price,
                    slippage=slippage_amount,
                    commission=commission,
                    stopaj=Decimal('0'),
                    net_proceeds=-(gross_value + commission),
                    trade_date=self.market.current_date.strftime("%Y-%m-%d"),
                    settlement_date=self.market.current_date.strftime("%Y-%m-%d"),
                    pnl=None
                ))
                logger.debug(f"[BACKTEST] BUY {quantity} {asset_code} @ {exec_price} (comm={commission})")
            else:
                logger.warning(
                    f"[BACKTEST] Insufficient cash for {asset_code}. "
                    f"Needed {total_cost}, have {self.tracker.cash_balance}"
                )
        else:
            # SELL
            existing = None
            for h in self.tracker.get_holdings():
                if h.asset_code == asset_code:
                    existing = h
                    break
            
            if existing and existing.quantity > Decimal("0"):
                sell_qty = min(quantity, existing.quantity)
                gross_val = exec_price * sell_qty
                comm = gross_val * comm_pct
                net_proceeds = gross_val - comm
                capital_gain = (exec_price - existing.cost_basis) * sell_qty
                
                # --- Stopaj (Withholding Tax) ---
                stopaj_amount = Decimal('0')
                if self.simulate_stopaj and capital_gain > Decimal('0'):
                    taxonomy = TaxonomyRegistry.get_taxonomy(actual_asset_type, asset_code)
                    stopaj_rate = taxonomy.stopaj_rate
                    stopaj_amount = capital_gain * stopaj_rate
                    net_proceeds -= stopaj_amount
                
                # --- Valör (Settlement Delay) ---
                settlement_date = self.market.current_date
                if self.simulate_valor:
                    taxonomy = TaxonomyRegistry.get_taxonomy(actual_asset_type, asset_code)
                    valor_days = taxonomy.valor_sell_days
                    if valor_days > 0:
                        settlement_date = _add_business_days(self.market.current_date, valor_days)
                        self.pending_settlements.append({
                            'settlement_date': settlement_date,
                            'amount': net_proceeds,
                            'asset_code': asset_code,
                            'trade_date': self.market.current_date,
                        })
                        logger.debug(
                            f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                            f"(comm={comm}, stopaj={stopaj_amount}, "
                            f"settlement T+{valor_days} on {settlement_date})"
                        )
                    else:
                        # T+0 settlement: immediate cash credit
                        self.tracker.cash_balance += net_proceeds
                        logger.debug(
                            f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                            f"(comm={comm}, stopaj={stopaj_amount}, T+0)"
                        )
                else:
                    # No valör simulation: immediate credit
                    self.tracker.cash_balance += net_proceeds
                    logger.debug(
                        f"[BACKTEST] SELL {sell_qty} {asset_code} @ {exec_price} "
                        f"(comm={comm}, stopaj={stopaj_amount})"
                    )
                
                existing.quantity -= sell_qty
                if existing.quantity <= Decimal("1e-8"):
                    self.tracker._storage.delete_holding(asset_code)
                
                trade.quantity = sell_qty
                trade.notes = (
                    f"commission={comm}, slippage={slippage_amount}, "
                    f"stopaj={stopaj_amount}, net={net_proceeds}"
                )
                self.executed_trades.append(trade)
                self.trade_records.append(TradeRecord(
                    asset_code=asset_code,
                    action=action.value if hasattr(action, 'value') else str(action),
                    quantity=sell_qty,
                    execution_price=exec_price,
                    base_price=base_price,
                    slippage=slippage_amount,
                    commission=comm,
                    stopaj=stopaj_amount,
                    net_proceeds=net_proceeds,
                    trade_date=self.market.current_date.strftime("%Y-%m-%d"),
                    settlement_date=settlement_date.strftime("%Y-%m-%d"),
                    pnl=capital_gain - comm - stopaj_amount
                ))
                
        return trade
