CREATE TABLE IF NOT EXISTS pending_settlements (
    id TEXT PRIMARY KEY,
    trade_id TEXT,
    asset_code TEXT,
    action TEXT,
    amount TEXT,
    settlement_date TEXT,
    status TEXT DEFAULT 'PENDING',
    created_at TEXT
);
