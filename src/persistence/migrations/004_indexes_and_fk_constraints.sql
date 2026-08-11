-- Migration 004: Performance Indexes, Foreign Keys, and Nullability Constraints

-- 1. Create missing performance composite indexes
CREATE INDEX IF NOT EXISTS idx_signals_asset_action ON signals(asset_code, action, created_at);
CREATE INDEX IF NOT EXISTS idx_pending_trades_status_date ON pending_trades(status, date);
CREATE INDEX IF NOT EXISTS idx_sync_log_started_at ON sync_log(started_at DESC);

-- 2. Upgrade pending_settlements table schema to enforce NOT NULL constraints
CREATE TABLE IF NOT EXISTS pending_settlements_new (
    id TEXT PRIMARY KEY,
    trade_id TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    action TEXT NOT NULL,
    amount TEXT NOT NULL,
    settlement_date TEXT NOT NULL,
    status TEXT DEFAULT 'PENDING' NOT NULL,
    created_at TEXT NOT NULL
);

INSERT INTO pending_settlements_new (id, trade_id, asset_code, action, amount, settlement_date, status, created_at)
SELECT 
    id, 
    COALESCE(trade_id, ''), 
    COALESCE(asset_code, ''), 
    COALESCE(action, ''), 
    COALESCE(amount, '0'), 
    COALESCE(settlement_date, ''), 
    COALESCE(status, 'PENDING'), 
    COALESCE(created_at, datetime('now'))
FROM pending_settlements;

DROP TABLE pending_settlements;
ALTER TABLE pending_settlements_new RENAME TO pending_settlements;

-- 3. Create index for upgraded pending_settlements
CREATE INDEX IF NOT EXISTS idx_pending_settlements_status_date ON pending_settlements(status, settlement_date);
