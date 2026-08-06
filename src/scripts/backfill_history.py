import os
import sys
import sqlite3
import json
import urllib.request
import time
from datetime import datetime, timedelta, date
from decimal import Decimal
from collections import defaultdict

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__))))

from src.core.models import AssetType, PortfolioSnapshot
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter
from src.core.config import AppConfig

try:
    from pytefas import Crawler
except ImportError:
    print("pytefas is not installed. Please install it.")
    sys.exit(1)


def fetch_yahoo_history(symbol: str, start_ts: int, end_ts: int):
    url = f"https://query1.finance.yahoo.com/v8/finance/chart/{symbol}?period1={start_ts}&period2={end_ts}&interval=1d"
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    try:
        res = urllib.request.urlopen(req, timeout=10)
        data = json.loads(res.read())

        result = {}
        if data.get("chart", {}).get("result"):
            res_data = data["chart"]["result"][0]
            timestamps = res_data.get("timestamp", [])
            close_prices = res_data["indicators"]["quote"][0].get("close", [])

            for i, ts in enumerate(timestamps):
                if i < len(close_prices) and close_prices[i] is not None:
                    dt_str = datetime.fromtimestamp(ts).strftime("%Y-%m-%d")
                    result[dt_str] = Decimal(str(close_prices[i]))
        return result
    except Exception as e:
        print(f"Error fetching Yahoo data for {symbol}: {e}")
        return {}


def main():
    db_path = os.path.join(os.path.dirname(__file__), "data", "medici.db")
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row

    # 1. Get all trades
    trades = conn.execute("SELECT * FROM trades ORDER BY date ASC").fetchall()
    if not trades:
        print("No trades found. Nothing to backfill.")
        return

    start_date_str = trades[0]["date"][:10]
    start_date = datetime.strptime(start_date_str, "%Y-%m-%d").date()
    end_date = date.today() - timedelta(days=1)

    if start_date > end_date:
        print("First trade is today or in the future. Nothing to backfill.")
        return

    print(f"Backfilling from {start_date} to {end_date}")

    # Extract unique assets and their types
    assets = {}
    for t in trades:
        assets[t["asset_code"]] = t["asset_type"]

    # Also get assets from current holdings
    current_holdings_rows = conn.execute("SELECT * FROM holdings").fetchall()
    for row in current_holdings_rows:
        assets[row["asset_code"]] = row["asset_type"]

    # 2. Fetch Historical Prices
    historical_prices = defaultdict(dict)

    # TEFAS Data
    tefas_funds = [
        code
        for code in assets.keys()
        if len(code) == 3 and code not in ("GLD", "USD", "EUR")
    ]
    if tefas_funds:
        print("Fetching TEFAS history...")
        crawler = Crawler()
        start_date_str_tefas = start_date.strftime("%Y-%m-%d")
        end_date_str_tefas = end_date.strftime("%Y-%m-%d")

        for fund in tefas_funds:
            print(f"  - {fund}")
            try:
                history = crawler.fetch(
                    start=start_date_str_tefas,
                    end=end_date_str_tefas,
                    fund_code=fund,
                    columns="info",
                )
                for _, row in history.iterrows():
                    d_str = row["date"]
                    historical_prices[d_str][fund] = Decimal(str(row["price"]))
            except Exception as e:
                print(f"Failed to fetch TEFAS for {fund}: {e}")
            time.sleep(1)

    # Yahoo Data
    start_ts = int(
        datetime(start_date.year, start_date.month, start_date.day).timestamp()
    )
    end_ts = int(
        datetime(end_date.year, end_date.month, end_date.day, 23, 59, 59).timestamp()
    )

    print("Fetching Yahoo history...")
    usd_try_history = fetch_yahoo_history("TRY=X", start_ts, end_ts)
    gold_oz_history = fetch_yahoo_history("GC=F", start_ts, end_ts)

    stocks = [
        code
        for code in assets.keys()
        if code not in tefas_funds and code not in ("GLD", "USD", "EUR")
    ]
    stock_histories = {}
    for stock in stocks:
        print(f"  - {stock}.IS")
        stock_histories[stock] = fetch_yahoo_history(f"{stock}.IS", start_ts, end_ts)

    # 3. Simulate Day by Day BACKWARDS

    # Get current cash
    cash_row = conn.execute("SELECT * FROM cash_balance LIMIT 1").fetchone()
    current_cash = Decimal(str(cash_row["balance"])) if cash_row else Decimal("0")

    # Get current holdings
    current_qty = defaultdict(Decimal)
    for row in current_holdings_rows:
        current_qty[row["asset_code"]] = Decimal(str(row["quantity"]))

    conn.execute(
        "DELETE FROM portfolio_snapshots WHERE timestamp < ?",
        (date.today().isoformat(),),
    )
    conn.commit()

    adapter = SQLiteAdapter(db_path)

    # First, reverse trades that happened TODAY to find the state at the end of `end_date` (yesterday)
    today_str = date.today().strftime("%Y-%m-%d")
    today_trades = [t for t in trades if t["date"][:10] >= today_str]

    running_cash = current_cash
    running_qty = current_qty.copy()

    for t in reversed(today_trades):
        qty = Decimal(str(t["quantity"]))
        price = Decimal(str(t["price"]))
        total = qty * price
        if t["action"] == "BUY":
            running_qty[t["asset_code"]] -= qty
            running_cash += total
        elif t["action"] == "SELL":
            running_qty[t["asset_code"]] += qty
            running_cash -= total

    snapshots_to_save = []

    last_known_usd = Decimal("33.0")
    last_known_prices = {}

    current_date = end_date
    while current_date >= start_date:
        d_str = current_date.strftime("%Y-%m-%d")

        # Determine prices for this day
        if d_str in usd_try_history:
            last_known_usd = usd_try_history[d_str]
        if d_str in gold_oz_history:
            gram_usd = gold_oz_history[d_str] / Decimal("31.1035")
            last_known_prices["GLD"] = gram_usd * last_known_usd
        for fund in tefas_funds:
            if d_str in historical_prices and fund in historical_prices[d_str]:
                last_known_prices[fund] = historical_prices[d_str][fund]
        for stock in stocks:
            if d_str in stock_histories[stock]:
                last_known_prices[stock] = stock_histories[stock][d_str]

        # Calculate value
        total_value = running_cash
        snapshot_holdings = []
        snapshot_allocation = {}

        for asset, qty in running_qty.items():
            if qty > Decimal("0"):
                price = last_known_prices.get(asset)
                if not price:
                    price = Decimal("0")
                    for t in trades:
                        if t["asset_code"] == asset:
                            price = Decimal(str(t["price"]))
                            break

                value = qty * price
                total_value += value

                atype = assets.get(asset, "UNKNOWN")
                snapshot_holdings.append(
                    {
                        "asset_code": asset,
                        "quantity": str(qty),
                        "current_price": str(price),
                        "total_value": str(value),
                        "type": atype,
                    }
                )
                snapshot_allocation[atype] = (
                    snapshot_allocation.get(atype, Decimal("0")) + value
                )

        alloc_str = {k: str(v) for k, v in snapshot_allocation.items()}
        alloc_str["CASH"] = str(running_cash)

        d_iso = current_date.isoformat() + "T18:00:00+03:00"
        snap = PortfolioSnapshot(
            timestamp=datetime.fromisoformat(d_iso),
            total_value=total_value,
            holdings=snapshot_holdings,
            allocation=alloc_str,
            daily_pnl=Decimal("0"),
        )
        snapshots_to_save.append(snap)

        # Now reverse the trades of THIS day to find the state for the PREVIOUS day
        day_trades = [t for t in trades if t["date"][:10] == d_str]
        for t in reversed(day_trades):
            qty = Decimal(str(t["quantity"]))
            price = Decimal(str(t["price"]))
            total = qty * price
            if t["action"] == "BUY":
                running_qty[t["asset_code"]] -= qty
                running_cash += total
                last_known_prices[t["asset_code"]] = price
            elif t["action"] == "SELL":
                running_qty[t["asset_code"]] += qty
                running_cash -= total
                last_known_prices[t["asset_code"]] = price

        current_date -= timedelta(days=1)

    snapshots_to_save.reverse()
    for snap in snapshots_to_save:
        adapter.save_portfolio_snapshot(snap)
        print(f"Saved snapshot for {snap.timestamp.date()}: {snap.total_value} TL")

    print("Backfill complete.")


if __name__ == "__main__":
    main()
