import pytest
from decimal import Decimal
from src.portfolio.rebalancer import Rebalancer
from src.core.models import AllocationTarget, AssetType, TradeAction, MarketRegime
from src.core.config import PortfolioConfig

def test_rebalancer_no_drift():
    targets = [
        AllocationTarget('IPB', AssetType.MONEY_MARKET, 0.75, 0.65, 0.85),
        AllocationTarget('DJIST', AssetType.EQUITY, 0.25, 0.15, 0.35)
    ]
    config = PortfolioConfig(
        active_regime=MarketRegime.NEUTRAL,
        regime_targets={MarketRegime.NEUTRAL: targets},
        rebalance_drift_threshold=0.07
    )
    rebalancer = Rebalancer(config)
    
    current_allocation = {'IPB': 0.74, 'DJIST': 0.26}
    assert not rebalancer.needs_rebalance(current_allocation)
    
    orders = rebalancer.generate_rebalance_orders(current_allocation, Decimal('1000'))
    assert len(orders) == 0

def test_rebalancer_needs_drift():
    targets = [
        AllocationTarget('IPB', AssetType.MONEY_MARKET, 0.75, 0.65, 0.85),
        AllocationTarget('DJIST', AssetType.EQUITY, 0.25, 0.15, 0.35)
    ]
    config = PortfolioConfig(
        active_regime=MarketRegime.NEUTRAL,
        regime_targets={MarketRegime.NEUTRAL: targets},
        rebalance_drift_threshold=0.07
    )
    rebalancer = Rebalancer(config)
    
    # 11% drift -> 64% / 36%, which exceeds the 0.07 (7%) drift threshold and min/max bounds
    current_allocation = {'IPB': 0.64, 'DJIST': 0.36}
    assert rebalancer.needs_rebalance(current_allocation)
    
    drift = rebalancer.check_drift(current_allocation)
    assert round(drift['IPB'], 2) == -0.11
    assert round(drift['DJIST'], 2) == 0.11

    orders = rebalancer.generate_rebalance_orders(current_allocation, Decimal('1000'))
    # Expect BUY IPB to reach 750 (current 640) -> BUY 110
    # Expect SELL DJIST to reach 250 (current 360) -> SELL 110
    assert len(orders) == 2
    
    buy_order = next(o for o in orders if o.action == TradeAction.BUY)
    sell_order = next(o for o in orders if o.action == TradeAction.SELL)
    
    assert buy_order.asset_code == 'IPB'
    assert buy_order.amount == Decimal('110')
    
    assert sell_order.asset_code == 'DJIST'
    assert sell_order.amount == Decimal('110')
