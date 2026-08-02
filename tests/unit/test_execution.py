import pytest
from datetime import datetime
from decimal import Decimal

from src.core.models import Order, TradeAction, ExecutionStatus
from src.execution.oems import OrderExecutionSystem

def test_oems_tefas_cutoff():
    oems = OrderExecutionSystem(tefas_cutoff_hour=13, tefas_cutoff_minute=30)
    
    order = Order(asset_code='TIE', action=TradeAction.BUY, amount=Decimal('1000'), reason='')
    
    # Eval at 14:00 (past cutoff)
    eval_time = datetime(2026, 7, 23, 14, 0)
    
    processed = oems.process_orders([order], {}, eval_time=eval_time)
    
    assert len(processed) == 1
    assert processed[0].status == ExecutionStatus.QUEUED
    assert "cutoff" in processed[0].execution_notes

def test_oems_taban_lockup():
    oems = OrderExecutionSystem()
    
    order = Order(asset_code='TIE', action=TradeAction.SELL, amount=Decimal('1000'), reason='')
    
    # 10:00 AM (before cutoff)
    eval_time = datetime(2026, 7, 23, 10, 0)
    
    daily_changes = {'TIE': -0.098} # -9.8% drop
    
    processed = oems.process_orders([order], daily_changes, eval_time=eval_time)
    
    assert len(processed) == 1
    assert processed[0].status == ExecutionStatus.REJECTED
    assert "Taban limit down" in processed[0].execution_notes

def test_oems_normal_execution():
    oems = OrderExecutionSystem()
    
    order = Order(asset_code='TIE', action=TradeAction.BUY, amount=Decimal('1000'), reason='')
    
    eval_time = datetime(2026, 7, 23, 10, 0)
    
    processed = oems.process_orders([order], {}, eval_time=eval_time)
    
    assert len(processed) == 1
    assert processed[0].status == ExecutionStatus.PENDING
