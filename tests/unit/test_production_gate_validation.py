import pytest

from src.backtest.metrics import PerformanceMetrics
from src.core.models import ProductionGateReport


@pytest.mark.unit
def test_production_gate_validation_pass():
    report = PerformanceMetrics.evaluate_production_gate(
        dsr_p_value=0.012,
        wfe=0.68,
        plateau_breadth=0.92,
        cliff_risk=0.08,
        trade_count=120,
    )
    assert isinstance(report, ProductionGateReport)
    assert report.is_production_ready is True
    assert report.dsr_passed is True
    assert report.wfe_passed is True
    assert report.plateau_passed is True
    assert report.cliff_passed is True
    assert report.trade_count_passed is True
    assert len(report.rejection_reasons) == 0


@pytest.mark.unit
def test_production_gate_validation_overfit_rejection():
    # Overfit spike: Low plateau breadth, high cliff risk
    report = PerformanceMetrics.evaluate_production_gate(
        dsr_p_value=0.25,
        wfe=0.30,
        plateau_breadth=0.25,
        cliff_risk=0.45,
        trade_count=15,
    )
    assert report.is_production_ready is False
    assert report.dsr_passed is False
    assert report.wfe_passed is False
    assert report.plateau_passed is False
    assert report.cliff_passed is False
    assert report.trade_count_passed is False
    assert len(report.rejection_reasons) >= 4


@pytest.mark.unit
def test_production_gate_validation_no_wfe_fallback():
    # When WFE is None (no walk-forward requested), still evaluates other 3 gates
    report = PerformanceMetrics.evaluate_production_gate(
        dsr_p_value=0.02,
        wfe=None,
        plateau_breadth=0.85,
        cliff_risk=0.10,
        trade_count=50,
    )
    assert report.is_production_ready is True
    assert report.wfe is None
    assert report.wfe_passed is True
