from datetime import date
from decimal import Decimal
from unittest.mock import MagicMock

import pytest

from src.backtest.data_loader import HistoricalDataLoader
from src.backtest.engine import BacktestEngine
from src.backtest.models import BacktestConfig
from src.core.config import AppConfig
from src.dashboard.routes.backtest import CSVExportRequest, export_trades_csv
from src.portfolio.allocator import PortfolioAllocator
from src.signals.engine import SignalEngine
from src.signals.rules import StrategyRules


@pytest.mark.asyncio
async def test_end_to_end_backtest_data_integrity_and_csv_export():
    """Verify that multi-asset backtesting maintains data integrity, integer lots, and clean CSV export."""
    mock_tefas = MagicMock()
    mock_gold = MagicMock()
    mock_tcmb = MagicMock()

    data_loader = HistoricalDataLoader(mock_tefas, mock_gold, mock_tcmb)

    # Set up realistic price histories for GLD, TI3, THYAO
    # 2023-01-02 to 2023-01-10
    dates = [
        "2023-01-02",
        "2023-01-03",
        "2023-01-04",
        "2023-01-05",
        "2023-01-06",
        "2023-01-09",
        "2023-01-10",
    ]

    for d_str in dates:
        data_loader.price_history[d_str] = {
            "GLD": Decimal("1105.50"),
            "TI3": Decimal("425.80"),
            "THYAO": Decimal("144.50"),
        }
        data_loader.volume_history[d_str] = {
            "GLD": 1_000_000.0,
            "TI3": 1_000_000.0,
            "THYAO": 5_000_000.0,
        }

    config = BacktestConfig(
        start_date=date(2023, 1, 2),
        end_date=date(2023, 1, 10),
        initial_capital=Decimal("100000.0"),
        funds_to_trade=["GLD", "TI3", "THYAO"],
        bist_commission_pct=Decimal("0.0005"),
        tefas_commission_pct=Decimal("0.0"),
        bist_slippage_pct=Decimal("0.001"),
    )

    rules = StrategyRules()
    signal_engine = SignalEngine(rules=rules, storage=MagicMock())
    allocator = PortfolioAllocator()
    app_config = AppConfig()

    engine = BacktestEngine(config, data_loader, signal_engine, allocator, app_config)
    result = engine.run(funds_to_trade=["GLD", "TI3", "THYAO"])

    assert result is not None
    assert result.final_value > Decimal("0")
    # Final value must be realistic (around 100k initial capital, definitely < 1M TL)
    assert result.final_value < Decimal("1000000.0"), (
        f"Unrealistic portfolio value: {result.final_value}"
    )

    # Check executed trades
    for t in engine.oems.executed_trades:
        if t.asset_code == "THYAO":
            assert t.quantity % Decimal("1") == Decimal("0"), (
                f"THYAO executed with fractional quantity: {t.quantity}"
            )
        if t.asset_code == "GLD":
            assert t.price > Decimal("500.0"), (
                f"GLD executed with corrupt sub-lira price: {t.price}"
            )

    # Verify CSV export
    trade_dicts = [
        {
            "trade_date": tr.trade_date,
            "settlement_date": tr.settlement_date,
            "asset_code": tr.asset_code,
            "action": tr.action,
            "quantity": tr.quantity,
            "execution_price": tr.execution_price,
            "commission": tr.commission,
            "stopaj": tr.stopaj,
            "net_proceeds": tr.net_proceeds,
            "pnl": tr.pnl,
        }
        for tr in engine.oems.trade_records
    ]

    req = CSVExportRequest(trades=trade_dicts)
    resp = export_trades_csv(req)
    chunks = []
    async for chunk in resp.body_iterator:
        chunks.append(chunk)
    csv_text = b"".join(chunks).decode("utf-8")

    assert "0E-" not in csv_text, "Scientific notation found in CSV"
    assert "'-" not in csv_text, "Corrupted negative quote found in CSV"
