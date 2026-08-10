import sys

sys.path.insert(0, ".")
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

storage = SQLiteAdapter("data/medici.db")
try:
    pending = storage.get_pending_trades()
    for t in pending:
        if getattr(t, "asset_code", "") == "TI1":
            storage.update_pending_trade_status(t.id, "rejected")
    print("Cleaned TI1 pending trades.")
finally:
    storage.close()
