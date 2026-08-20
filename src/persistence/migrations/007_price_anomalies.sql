-- Price anomalies and unrecorded corporate action candidates
CREATE TABLE IF NOT EXISTS price_anomalies (
    id TEXT PRIMARY KEY,
    asset_code TEXT NOT NULL,
    asset_type TEXT NOT NULL,
    anomaly_date TEXT NOT NULL,
    raw_price TEXT NOT NULL,
    imputed_price TEXT NOT NULL,
    z_score REAL NOT NULL,
    anomaly_type TEXT NOT NULL,
    resolution TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_price_anomalies_asset_date 
ON price_anomalies(asset_code, anomaly_date);
