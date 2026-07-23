from decimal import Decimal
from datetime import datetime, timezone
import uuid
from src.core.models import Holding, Trade, TradeAction, AssetType
from src.core.ports import StoragePort

class PortfolioTracker:
    """Manages holdings and trade history."""
    
    def __init__(self, storage: StoragePort):
        self._storage = storage
    
    def record_trade(self, asset_code: str, asset_type: AssetType, action: TradeAction, 
                     quantity: Decimal, price: Decimal, notes: str = '', timestamp: datetime = None) -> Trade:
        """Record a trade and update holdings accordingly.
        For BUY: increases holding quantity, updates cost basis (weighted average).
        For SELL: decreases holding quantity, cost basis stays per-unit.
        """
        trade_time = timestamp or datetime.now(timezone.utc)
        trade = Trade(
            id=str(uuid.uuid4()),
            asset_code=asset_code,
            asset_type=asset_type,
            action=action,
            quantity=quantity,
            price=price,
            date=trade_time,
            notes=notes
        )
        self._storage.save_trade(trade)
        
        holding = self._storage.get_holding(asset_code)
        
        trade_cost = quantity * price
        
        if action == TradeAction.BUY:
            # Check sufficient cash balance
            cash = self._storage.get_cash_balance()
            if cash < trade_cost:
                raise ValueError(f"Yetersiz bakiye: ₺{trade_cost:.2f} gerekli, mevcut bakiye: ₺{cash:.2f}")
            
            # Deduct cash
            self._storage.set_cash_balance(cash - trade_cost)
            
            if holding:
                old_qty = holding.quantity
                old_cost_basis = holding.cost_basis
                new_qty = old_qty + quantity
                # Update cost basis using weighted average
                new_cost_basis = ((old_cost_basis * old_qty) + (price * quantity)) / new_qty
                holding.quantity = new_qty
                holding.cost_basis = new_cost_basis
                holding.purchase_date = trade_time
            else:
                holding = Holding(
                    asset_code=asset_code,
                    asset_type=asset_type,
                    quantity=quantity,
                    cost_basis=price,
                    purchase_date=trade_time
                )
            self._storage.save_holding(holding)
            
        elif action == TradeAction.SELL:
            if holding:
                # Due to float/decimal math on the frontend when selling by AMOUNT,
                # a microscopic quantity might remain (e.g. 0.000003). 
                # If the remaining is less than 0.0001, we consider it fully sold.
                if holding.quantity < quantity and (holding.quantity - quantity) < Decimal('-0.0001'):
                    raise ValueError(f"Insufficient quantity to sell {quantity} of {asset_code}. Current holding: {holding.quantity}")
                
                # Credit cash
                cash = self._storage.get_cash_balance()
                self._storage.set_cash_balance(cash + trade_cost)
                
                holding.quantity -= quantity
                holding.purchase_date = trade_time
                if holding.quantity <= Decimal('0.0001'):
                    self._storage.delete_holding(asset_code)
                else:
                    self._storage.save_holding(holding)
            else:
                raise ValueError(f"Cannot sell {asset_code}: Holding not found")
                
        return trade
    
    def get_holdings(self) -> list[Holding]:
        """Get all current holdings."""
        return self._storage.get_holdings()
    
    def get_holding(self, asset_code: str) -> Holding | None:
        """Get a specific holding."""
        return self._storage.get_holding(asset_code)
    
    def get_trade_history(self) -> list[Trade]:
        """Get all trades."""
        return self._storage.get_trade_history()
