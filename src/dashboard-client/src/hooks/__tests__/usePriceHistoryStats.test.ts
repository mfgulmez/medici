import { describe, it, expect } from 'vitest';
import { renderHook, act } from '@testing-library/react';
import { useTimeframe, usePriceHistoryStats, TIMEFRAMES } from '../usePriceHistoryStats';

describe('usePriceHistoryStats & useTimeframe hooks', () => {
  it('useTimeframe initializes with default timeframe and computes startDate', () => {
    const { result } = renderHook(() => useTimeframe('1M'));
    expect(result.current.timeframe).toBe('1M');
    expect(result.current.selectedTf.days).toBe(30);
    expect(result.current.startDate).toMatch(/^\d{4}-\d{2}-\d{2}$/);

    act(() => {
      result.current.setTimeframe('1Y');
    });
    expect(result.current.timeframe).toBe('1Y');
    expect(result.current.selectedTf.days).toBe(365);
  });

  it('usePriceHistoryStats calculates min, max, avg, and changePct', () => {
    const mockData = {
      data: [
        { date: '2026-01-01', price: '100' },
        { date: '2026-01-15', price: '120' },
        { date: '2026-01-30', price: '150' },
      ],
    };

    const { result } = renderHook(() => usePriceHistoryStats(mockData, 150, '2026-01-01'));

    expect(result.current.stats.min).toBe(100);
    expect(result.current.stats.max).toBe(150);
    expect(result.current.stats.avg).toBeCloseTo(123.33, 1);
    expect(result.current.stats.changePct).toBe(50);
    expect(result.current.normalizedHistory.length).toBe(3);
  });

  it('usePriceHistoryStats handles empty data gracefully', () => {
    const { result } = renderHook(() => usePriceHistoryStats(null, 250, '2026-01-01'));

    expect(result.current.stats.min).toBe(250);
    expect(result.current.stats.max).toBe(250);
    expect(result.current.stats.avg).toBe(250);
    expect(result.current.stats.changePct).toBe(0);
  });
});
