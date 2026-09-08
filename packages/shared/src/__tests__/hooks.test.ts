import { describe, it, expect } from 'vitest';
import {
  usePortfolio,
  usePerformance,
  useSignals,
  useMarketOverview,
  useTrades,
} from '../index';

describe('Shared query hooks', () => {
  it('exports all expected hooks as functions', () => {
    expect(typeof usePortfolio).toBe('function');
    expect(typeof usePerformance).toBe('function');
    expect(typeof useSignals).toBe('function');
    expect(typeof useMarketOverview).toBe('function');
    expect(typeof useTrades).toBe('function');
  });
});
