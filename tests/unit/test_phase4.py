"""
Unit tests for Faz 4 features: Regime-based position sizing and Sensitivity Analyzer.
"""

import pytest
from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig, TradeRecord
from src.core.models import MarketRegime, TradeAction
from src.backtest.sensitivity import SensitivityAnalyzer, SensitivityPoint


class TestPhase4Features:
    def test_regime_scaling_bear_market(self):
        """In BEAR regime, BUY order execution quantity should be scaled down by 50%."""
        cfg = BacktestConfig(
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 5),
            initial_capital=Decimal("100000"),
        )

        # Mocks
        loader = MagicMock()
        loader.get_price.return_value = Decimal("10.0")

        signal_engine = MagicMock()
        signal_engine.get_active_signals.return_value = []

        allocator = MagicMock()

        engine = BacktestEngine(
            config=cfg,
            data_loader=loader,
            signal_engine=signal_engine,
            allocator=allocator,
            app_config=None,
        )

        # Force BEAR regime
        engine.current_regime = MarketRegime.BEAR

        # Mock signal & allocation order
        mock_signal = MagicMock()
        signal_engine.evaluate.return_value = [mock_signal]

        mock_order = MagicMock()
        mock_order.asset_code = "TIE"
        mock_order.action = TradeAction.BUY
        mock_order.amount = Decimal("10000")  # 10,000 TL buy order
        mock_order.order_type = "MARKET"
        allocator.allocate.return_value = [mock_order]

        # Run one day simulation using Event
        from src.core.events import MarketEvent

        engine._current_funds = ["TEFAS:TIE"]
        engine._update_regime = MagicMock()
        engine._process_market_event(
            MarketEvent(date=date(2025, 1, 2), asset_code="MARKET", price=0.0)
        )
        while not engine.events.empty():
            ev = engine.events.get()
            if ev.type.value == "ORDER" or str(ev.type) == "EventType.ORDER":
                engine._process_order_event(ev)

        # Check OEMS executed trade
        executed = engine.oems.executed_trades
        assert len(executed) == 1
        trade = executed[0]

        # Price = 10.0. Standard amount = 10000 -> 1000 qty.
        # In BEAR regime -> scaled by 50% = 5000 TL -> 500 qty.
        assert trade.quantity == Decimal("500")

    def test_regime_scaling_bull_market(self):
        """In BULL regime, BUY order execution should use full size (100%)."""
        cfg = BacktestConfig(
            start_date=date(2025, 1, 1),
            end_date=date(2025, 1, 5),
            initial_capital=Decimal("100000"),
        )

        loader = MagicMock()
        loader.get_price.return_value = Decimal("10.0")

        signal_engine = MagicMock()
        signal_engine.get_active_signals.return_value = []
        allocator = MagicMock()

        engine = BacktestEngine(
            config=cfg,
            data_loader=loader,
            signal_engine=signal_engine,
            allocator=allocator,
            app_config=None,
        )

        # Force BULL regime
        engine.current_regime = MarketRegime.BULL

        mock_order = MagicMock()
        mock_order.asset_code = "TIE"
        mock_order.action = TradeAction.BUY
        mock_order.amount = Decimal("10000")
        mock_order.order_type = "MARKET"
        allocator.allocate.return_value = [mock_order]
        signal_engine.evaluate.return_value = [MagicMock()]

        from src.core.events import MarketEvent

        engine._current_funds = ["TEFAS:TIE"]
        engine._update_regime = MagicMock()
        engine._process_market_event(
            MarketEvent(date=date(2025, 1, 2), asset_code="MARKET", price=0.0)
        )
        while not engine.events.empty():
            ev = engine.events.get()
            if ev.type.value == "ORDER" or str(ev.type) == "EventType.ORDER":
                engine._process_order_event(ev)

        executed = engine.oems.executed_trades
        assert len(executed) == 1
        # Full size -> 1000 qty
        assert executed[0].quantity == Decimal("1000")

    def test_sensitivity_analyzer(self):
        """SensitivityAnalyzer should run grid evaluation and return matrix."""
        mock_engine = MagicMock()
        mock_result = MagicMock()
        mock_result.sharpe_ratio = 1.2
        mock_result.total_return_pct = 15.0
        mock_result.max_drawdown_pct = 5.0
        mock_engine.run.return_value = mock_result
        mock_engine.signal_engine.rules = {
            "rsi_oversold": 25,
            "dip_buy_atr_multiplier": 2.0,
        }

        analyzer = SensitivityAnalyzer(mock_engine)

        res = analyzer.analyze_2d(
            funds=["TEFAS:TIE"],
            param1_name="rsi_oversold",
            param1_range=[20, 25],
            param2_name="dip_buy_atr_multiplier",
            param2_range=[1.5, 2.0],
        )

        assert res["param1_name"] == "rsi_oversold"
        assert res["total_points_evaluated"] == 4
        assert len(res["sharpe_matrix"]) == 2
        assert len(res["sharpe_matrix"][0]) == 2
        assert res["mean_sharpe"] == 1.2
        assert res["is_stable"] is True
