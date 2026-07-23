CREATE TABLE IF NOT EXISTS kap_disclosures (
    id TEXT PRIMARY KEY,
    disclosure_index INTEGER UNIQUE NOT NULL,
    stock_code TEXT NOT NULL,
    company_name TEXT NOT NULL,
    subject TEXT NOT NULL,
    summary TEXT,
    publish_date TEXT NOT NULL,
    disclosure_class TEXT NOT NULL,
    event_type TEXT,
    sentiment TEXT,
    impact_score REAL,
    summary_tr TEXT,
    urgency TEXT,
    is_processed INTEGER DEFAULT 0,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_kap_stock ON kap_disclosures(stock_code);
CREATE INDEX IF NOT EXISTS idx_kap_date ON kap_disclosures(publish_date);
CREATE INDEX IF NOT EXISTS idx_kap_index ON kap_disclosures(disclosure_index);
