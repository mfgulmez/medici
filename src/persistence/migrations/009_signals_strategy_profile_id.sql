-- Migration 009: Add strategy_profile_id column to signals table for model provenance
ALTER TABLE signals ADD COLUMN strategy_profile_id TEXT;
CREATE INDEX IF NOT EXISTS idx_signals_strategy_profile ON signals(strategy_profile_id);
