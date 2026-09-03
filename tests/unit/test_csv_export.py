from decimal import Decimal

import pytest

from src.core.utils import sanitize_csv_cell
from src.dashboard.routes.backtest import CSVExportRequest, export_trades_csv


def test_sanitize_csv_cell_numbers():
    """Verify negative numbers, Decimals, floats, ints are not corrupted with leading quotes."""
    assert sanitize_csv_cell(-1002.42) == -1002.42
    assert sanitize_csv_cell(Decimal("-1002.42")) == Decimal("-1002.42")
    assert sanitize_csv_cell("-1002.42") == "-1002.42"
    assert sanitize_csv_cell("-0.05") == "-0.05"
    assert sanitize_csv_cell("0.00") == "0.00"
    assert sanitize_csv_cell(123) == 123
    assert sanitize_csv_cell(0) == 0


def test_sanitize_csv_cell_escapes_formula_injection():
    """Verify CWE-1236 dangerous formula injection triggers are escaped."""
    assert sanitize_csv_cell("=cmd|' /C calc'!A0") == "'=cmd|' /C calc'!A0"
    assert sanitize_csv_cell("@SUM(A1:A10)") == "'@SUM(A1:A10)"
    assert sanitize_csv_cell("+2+5") == "'+2+5"
    assert sanitize_csv_cell("\tDDE") == "'\tDDE"
    assert sanitize_csv_cell("-SUM(A1:B1)") == "'-SUM(A1:B1)"
    assert sanitize_csv_cell("-cmd") == "'-cmd"


@pytest.mark.asyncio
async def test_export_trades_csv_route():
    """Verify export_trades_csv endpoint outputs clean formatted CSV lines."""
    req = CSVExportRequest(
        trades=[
            {
                "trade_date": "2023-01-02",
                "settlement_date": "2023-01-02",
                "asset_code": "GLD",
                "action": "BUY",
                "quantity": 10.5000,
                "execution_price": 1100.2500,
                "commission": "0E-18",
                "stopaj": 0,
                "net_proceeds": -11552.625,
                "pnl": None,
            },
            {
                "trade_date": "2023-01-03",
                "settlement_date": "2023-01-05",
                "asset_code": "THYAO",
                "action": "SELL",
                "quantity": 100.0,
                "execution_price": 145.50,
                "commission": 7.275,
                "stopaj": 0.0,
                "net_proceeds": 14542.725,
                "pnl": 550.00,
            },
        ]
    )

    response = export_trades_csv(req)
    # Read streaming body asynchronously
    chunks = []
    async for chunk in response.body_iterator:
        chunks.append(chunk)
    content = b"".join(chunks).decode("utf-8")
    lines = (
        content.strip().split("\r\n")
        if "\r\n" in content
        else content.strip().split("\n")
    )

    assert len(lines) == 3  # Header + 2 rows
    header = lines[0]
    row1 = lines[1]
    row2 = lines[2]

    assert (
        "Trade Date,Settlement Date,Asset Code,Action,Quantity,Price,Commission,Stopaj,Net Proceeds,P&L"
        in header
    )
    # Row 1 (BUY) check
    assert "'-11552" not in row1, (
        "Negative number should not contain leading single quote"
    )
    assert "0E-18" not in row1, "Scientific notation 0E-18 should be formatted as 0.00"
    assert "-11552.62" in row1 or "-11552.63" in row1
    assert "GLD,BUY" in row1
    assert row1.endswith("0.00") or row1.endswith(",")

    # Row 2 (SELL) check
    assert "THYAO,SELL,100" in row2
    assert "550.00" in row2
