-- Migration 011: Model Portfolios and SAA Risk Budgeting Registry
CREATE TABLE IF NOT EXISTS model_portfolios (
    id TEXT PRIMARY KEY,
    name TEXT NOT NULL,
    source_study_id TEXT,
    taxonomy_bounds TEXT NOT NULL DEFAULT '{}',
    asset_weights TEXT NOT NULL DEFAULT '{}',
    rebalance_drift_threshold REAL NOT NULL DEFAULT 0.05,
    is_active INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    updated_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_model_portfolios_active ON model_portfolios(is_active);
