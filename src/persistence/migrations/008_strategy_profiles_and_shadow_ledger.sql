-- Strategy Model Registry and Shadow Trading Ledger
CREATE TABLE IF NOT EXISTS strategy_profiles (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    taxonomy TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'STAGED',
    source_study_id TEXT,
    params TEXT NOT NULL,
    dsr_p_value REAL,
    wfe REAL,
    plateau_breadth REAL,
    cliff_risk REAL,
    created_at TEXT NOT NULL,
    promoted_at TEXT,
    promoted_by TEXT
);

CREATE INDEX IF NOT EXISTS idx_strategy_profiles_taxonomy_status ON strategy_profiles(taxonomy, status);

CREATE TABLE IF NOT EXISTS shadow_snapshots (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    snapshot_date TEXT NOT NULL,
    portfolio_value REAL NOT NULL,
    cash_balance REAL NOT NULL,
    daily_return REAL NOT NULL,
    tracking_error REAL NOT NULL,
    is_drift_detected INTEGER NOT NULL DEFAULT 0,
    FOREIGN KEY(profile_id) REFERENCES strategy_profiles(id)
);

CREATE INDEX IF NOT EXISTS idx_shadow_snapshots_profile_date ON shadow_snapshots(profile_id, snapshot_date);

CREATE TABLE IF NOT EXISTS shadow_trades (
    id TEXT PRIMARY KEY,
    profile_id TEXT NOT NULL,
    trade_date TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    action TEXT NOT NULL,
    quantity REAL NOT NULL,
    price REAL NOT NULL,
    simulated_price REAL NOT NULL,
    slippage_pct REAL NOT NULL,
    amount REAL NOT NULL,
    FOREIGN KEY(profile_id) REFERENCES strategy_profiles(id)
);

CREATE INDEX IF NOT EXISTS idx_shadow_trades_profile_date ON shadow_trades(profile_id, trade_date);
