import sys

sys.path.insert(0, ".")
from src.persistence.adapters.sqlite_adapter import SQLiteAdapter

storage = SQLiteAdapter("data/medici.db")
conn = storage.conn
if conn:
    cursor = conn.cursor()
    cursor.execute(
        "DELETE FROM pending_trades WHERE asset_code = 'TI1' AND status = 'pending'"
    )
    conn.commit()
print("Deleted TI1 pending trades.")
