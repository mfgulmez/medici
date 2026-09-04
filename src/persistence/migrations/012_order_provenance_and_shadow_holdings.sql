-- Migration 012: Order Provenance and Shadow Holdings
-- Adds baseline_daily_returns to strategy_profiles for SR 11-7 model degradation baseline.
-- Creates shadow_holdings table for real mark-to-market canary shadow valuation.

ALTER TABLE strategy_profiles ADD COLUMN baseline_daily_returns TEXT DEFAULT '[]';

CREATE TABLE IF NOT EXISTS shadow_holdings (
    profile_id TEXT NOT NULL,
    asset_code TEXT NOT NULL,
    quantity REAL NOT NULL,
    cost_basis REAL NOT NULL,
    updated_at TEXT NOT NULL,
    PRIMARY KEY (profile_id, asset_code),
    FOREIGN KEY(profile_id) REFERENCES strategy_profiles(id)
);

CREATE INDEX IF NOT EXISTS idx_shadow_holdings_profile ON shadow_holdings(profile_id);
