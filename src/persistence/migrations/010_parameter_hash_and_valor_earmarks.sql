-- Migration 010: Add parameter_hash, trigger_metrics to signals and create valor_earmarks table

ALTER TABLE signals ADD COLUMN parameter_hash TEXT DEFAULT '';
ALTER TABLE signals ADD COLUMN trigger_metrics TEXT DEFAULT '{}';

CREATE INDEX IF NOT EXISTS idx_signals_param_hash ON signals(parameter_hash);

CREATE TABLE IF NOT EXISTS valor_earmarks (
    id TEXT PRIMARY KEY,
    sell_order_id TEXT NOT NULL,
    ticker TEXT NOT NULL,
    amount REAL NOT NULL,
    trade_date TEXT NOT NULL,
    value_date TEXT NOT NULL,
    earmarked_for_buy_order_id TEXT,
    is_settled INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_valor_earmarks_value_date ON valor_earmarks(value_date);
CREATE INDEX IF NOT EXISTS idx_valor_earmarks_settled ON valor_earmarks(is_settled);
