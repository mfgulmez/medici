-- Migration 006: Historical Macro CPI (TÜFE) Time-Series and Release Dates

CREATE TABLE IF NOT EXISTS cpi_history (
    year_month TEXT PRIMARY KEY,        -- Format: 'YYYY-MM' (e.g. '2024-01')
    cpi_index REAL NOT NULL,           -- Raw CPI base index (2003=100)
    yoy_rate REAL,                     -- Annual YoY rate (e.g. 0.6486 = 64.86%)
    mom_rate REAL,                     -- Monthly MoM rate (e.g. 0.0453 = 4.53%)
    release_date TEXT NOT NULL,        -- Official publication date (e.g. '2024-02-03')
    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX IF NOT EXISTS idx_cpi_release_date ON cpi_history(release_date);
CREATE INDEX IF NOT EXISTS idx_cpi_year_month ON cpi_history(year_month);
