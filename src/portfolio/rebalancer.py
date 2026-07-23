from decimal import Decimal
from src.core.models import AllocationTarget, TradeAction, AssetType
from src.portfolio.models import RebalanceOrder, PortfolioSummary

class Rebalancer:
    """Detects allocation drift and generates rebalance orders."""
    
    def __init__(self, config):
        self._config = config
        
    @property
    def _targets(self) -> dict[str, AllocationTarget]:
        return {t.asset_code: t for t in self._config.targets}
        
    @property
    def _drift_threshold(self) -> float:
        return self._config.rebalance_drift_threshold
    
    def get_effective_allocation(self, summary: PortfolioSummary | dict[str, float]) -> dict[str, float]:
        """Calculates effective allocation, grouping IPOs into IPO_FUND and ignoring CASH."""
        if isinstance(summary, dict):
            return summary
        effective = {}
        for h in summary.holdings:
            # Skip CASH or DEPOSIT
            if h.asset_type in (AssetType.CASH, AssetType.DEPOSIT) or h.asset_code == 'CASH':
                continue
            
            if h.asset_type == AssetType.IPO:
                effective['IPO_FUND'] = effective.get('IPO_FUND', 0.0) + h.weight
            else:
                effective[h.asset_code] = effective.get(h.asset_code, 0.0) + h.weight
        return effective

    def check_drift(self, summary: PortfolioSummary | dict[str, float]) -> dict[str, float]:
        """Check how far each asset's weight has drifted from target."""
        effective_allocation = self.get_effective_allocation(summary)
        drifts = {}
        for asset_code, target in self._targets.items():
            current_weight = effective_allocation.get(asset_code, 0.0)
            drifts[asset_code] = current_weight - target.target_weight
            
        for asset_code, weight in effective_allocation.items():
            if asset_code not in self._targets:
                drifts[asset_code] = weight
                
        return drifts
    
    def needs_rebalance(self, summary: PortfolioSummary | dict[str, float]) -> bool:
        """Returns True if any asset has drifted beyond threshold."""
        drifts = self.check_drift(summary)
        return any(abs(drift) >= self._drift_threshold for drift in drifts.values())
    
    def generate_rebalance_orders(self, summary: PortfolioSummary | dict[str, float], total_value: Decimal = Decimal('0')) -> list[RebalanceOrder]:
        """Generate specific buy/sell orders to rebalance to targets."""
        effective_allocation = self.get_effective_allocation(summary)
        tot_val = getattr(summary, 'total_value', total_value)
        orders = []
        
        for asset_code, target in self._targets.items():
            current_weight = effective_allocation.get(asset_code, 0.0)
            if current_weight < target.min_weight or current_weight > target.max_weight:
                target_value = tot_val * Decimal(str(target.target_weight))
                current_value = tot_val * Decimal(str(current_weight))
                
                if current_value > target_value:
                    amount = current_value - target_value
                    orders.append(RebalanceOrder(
                        asset_code=asset_code,
                        action=TradeAction.SELL,
                        amount=amount,
                        current_weight=current_weight,
                        target_weight=target.target_weight,
                        reason=f"Weight {current_weight:.2%} exceeds max {target.max_weight:.2%}"
                    ))
                elif current_value < target_value:
                    amount = target_value - current_value
                    orders.append(RebalanceOrder(
                        asset_code=asset_code,
                        action=TradeAction.BUY,
                        amount=amount,
                        current_weight=current_weight,
                        target_weight=target.target_weight,
                        reason=f"Weight {current_weight:.2%} below min {target.min_weight:.2%}"
                    ))
                    
        for asset_code, weight in effective_allocation.items():
            if asset_code not in self._targets and weight > 0:
                current_value = total_value * Decimal(str(weight))
                orders.append(RebalanceOrder(
                    asset_code=asset_code,
                    action=TradeAction.SELL,
                    amount=current_value,
                    current_weight=weight,
                    target_weight=0.0,
                    reason=f"Asset not in target allocation"
                ))
                
        return orders
