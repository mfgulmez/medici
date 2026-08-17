"""
Medici SQLite Database Inspector Utility

Displays current holdings, cash balances, recent pending trades, executed trades,
and sync logs from the production database.
"""

import argparse
import pathlib
import sqlite3
import sys

# Resolve path relative to this script: src/scripts/inspect_db.py -> root -> data/medici.db
PROJECT_ROOT = pathlib.Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "medici.db"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Inspect Medici SQLite Database")
    parser.add_argument(
        "--limit-pending",
        type=int,
        default=5,
        help="Number of pending trades to display (default: 5)",
    )
    parser.add_argument(
        "--limit-trades",
        type=int,
        default=5,
        help="Number of executed trades to display (default: 5)",
    )
    parser.add_argument(
        "--limit-sync",
        type=int,
        default=3,
        help="Number of sync logs to display (default: 3)",
    )
    return parser.parse_args()


def main() -> None:
    if hasattr(sys.stdout, "reconfigure"):
        getattr(sys.stdout, "reconfigure")(encoding="utf-8")

    args = parse_args()

    if not DB_PATH.exists():
        print(f"Database not found at {DB_PATH}")
        sys.exit(1)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    print("=== GÜNCEL HOLDINGS (VARLIKLAR) ===")
    for r in cur.execute("SELECT * FROM holdings"):
        print(
            f"  - {r['asset_code']} ({r['asset_type']}): {r['quantity']} adet | Maliyet: {float(r['cost_basis']):.4f} TL | Alım Tarihi: {r['purchase_date']}"
        )

    print("\n=== NAKİT BAKİYESİ ===")
    for r in cur.execute("SELECT * FROM cash_balance"):
        print(
            f"  - {float(r['balance']):,.2f} TL (Son Güncelleme: {r['last_updated']})"
        )

    print("\n=== SON BEKLEYEN İŞLEMLER (PENDING TRADES) ===")
    for r in cur.execute(
        "SELECT * FROM pending_trades ORDER BY created_at DESC LIMIT ?",
        (args.limit_pending,),
    ):
        d = dict(r)
        print(
            f"  - [{d['created_at'][:19]}] {d['asset_code']} | {d['action']} {d['quantity']} adet | Fiyat: {d['price']} | Durum: {d['status'].upper()} (Kaynak: {d['source']})"
        )

    print("\n=== SON İŞLEMLER (TRADES) ===")
    for r in cur.execute(
        "SELECT * FROM trades ORDER BY id DESC LIMIT ?", (args.limit_trades,)
    ):
        d = dict(r)
        print(
            f"  - [{d['date'][:19]}] {d['asset_code']} | {d['action']} {d['quantity']} adet | Fiyat: {d['price']} | Not: {d.get('notes', '')}"
        )

    print("\n=== SON SYNC LOGLARI ===")
    for r in cur.execute(
        "SELECT * FROM sync_log ORDER BY id DESC LIMIT ?", (args.limit_sync,)
    ):
        d = dict(r)
        print(
            f"  - [{d['completed_at'][:19]}] {d['source'].upper()} -> {d['status'].upper()}: {d['summary']}"
        )

    conn.close()


if __name__ == "__main__":
    main()
