CREATE TABLE IF NOT EXISTS trades (
    id TEXT PRIMARY KEY,
    asset_code TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    action TEXT NOT NULL,
    quantity TEXT NOT NULL,  -- stored as text for Decimal precision
    price TEXT NOT NULL,
    date TEXT NOT NULL,  -- ISO 8601
    notes TEXT DEFAULT ''
);

CREATE TABLE IF NOT EXISTS holdings (
    asset_code TEXT PRIMARY KEY,
    asset_type TEXT NOT NULL,
    quantity TEXT NOT NULL,
    cost_basis TEXT NOT NULL,
    purchase_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS price_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    asset_code TEXT NOT NULL,
    price TEXT NOT NULL,
    timestamp TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS signals (
    id TEXT PRIMARY KEY,
    signal_type TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    action TEXT NOT NULL,
    confidence INTEGER NOT NULL,
    message TEXT NOT NULL,
    created_at TEXT NOT NULL,
    is_active INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS portfolio_snapshots (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    timestamp TEXT NOT NULL,
    total_value TEXT NOT NULL,
    holdings_json TEXT NOT NULL,
    allocation_json TEXT NOT NULL,
    daily_pnl TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS cash_balance (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    balance TEXT NOT NULL DEFAULT '0',
    last_updated TEXT NOT NULL
);

-- Indexes for common queries
CREATE INDEX IF NOT EXISTS idx_price_snapshots_asset ON price_snapshots(asset_code, timestamp);
CREATE INDEX IF NOT EXISTS idx_signals_active ON signals(is_active);
CREATE INDEX IF NOT EXISTS idx_portfolio_snapshots_time ON portfolio_snapshots(timestamp);
CREATE INDEX IF NOT EXISTS idx_trades_date ON trades(date);

CREATE TABLE IF NOT EXISTS sync_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,          -- 'email' or 'browser'
    status TEXT NOT NULL,          -- 'success', 'error', 'partial'
    started_at TEXT NOT NULL,
    completed_at TEXT,
    summary TEXT,
    error_detail TEXT
);

CREATE TABLE IF NOT EXISTS pending_trades (
    id TEXT PRIMARY KEY,
    asset_code TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    action TEXT NOT NULL,
    quantity TEXT NOT NULL,
    price TEXT NOT NULL,
    date TEXT NOT NULL,
    source TEXT NOT NULL,          -- 'email_parse' or 'browser_scrape'
    status TEXT DEFAULT 'pending', -- 'pending', 'approved', 'rejected'
    created_at TEXT NOT NULL
);

