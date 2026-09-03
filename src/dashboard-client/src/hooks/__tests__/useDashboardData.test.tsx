import React from 'react';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  usePortfolio,
  usePerformance,
  useSignals,
  useMarketOverview,
  useKap,
  useKapRaw,
  useMarketHistorical,
  useFundDetail,
  useBistDetail,
} from '../useDashboardData';
import api from '../../services/api';

vi.mock('../../services/api', () => ({
  default: {
    get: vi.fn(),
  },
}));

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: { retry: false },
    },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('useDashboardData hooks', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('usePortfolio fetches portfolio payload', async () => {
    const mockPortfolio = {
      total_value: '2450000.00',
      total_cost: '1980000.00',
      total_return: '470850.00',
      total_return_pct: 23.78,
      holdings: [],
      allocation: {},
      cash_balance: '500000.00',
    };
    (api.get as any).mockResolvedValueOnce(mockPortfolio);

    const { result } = renderHook(() => usePortfolio(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.total_value).toBe('2450000.00');
  });

  it('usePerformance fetches historical performance', async () => {
    const mockPerf = [{ date: '2026-01-01', total_value: 2000000 }];
    (api.get as any).mockResolvedValueOnce(mockPerf);

    const { result } = renderHook(() => usePerformance(30), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.length).toBe(1);
  });

  it('useSignals fetches active signals list', async () => {
    const mockSignals = [{ id: 1, asset_code: 'THYAO', signal_type: 'BUY', confidence: 0.85 }];
    (api.get as any).mockResolvedValueOnce(mockSignals);

    const { result } = renderHook(() => useSignals(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.length).toBe(1);
  });

  it('useMarketOverview fetches market summary', async () => {
    const mockMarket = { indices: [], stocks: [] };
    (api.get as any).mockResolvedValueOnce(mockMarket);

    const { result } = renderHook(() => useMarketOverview(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toBeDefined();
  });

  it('useKap and useKapRaw fetch KAP disclosures', async () => {
    (api.get as any).mockResolvedValueOnce([{ id: 'kap_1', title: 'Temettü' }]);
    (api.get as any).mockResolvedValueOnce({ raw: 'KAP text' });

    const { result: r1 } = renderHook(() => useKap(), { wrapper: createWrapper() });
    await waitFor(() => expect(r1.current.isSuccess).toBe(true));

    const { result: r2 } = renderHook(() => useKapRaw('THYAO'), { wrapper: createWrapper() });
    await waitFor(() => expect(r2.current.isSuccess).toBe(true));
  });

  it('useMarketHistorical fetches historical price points', async () => {
    (api.get as any).mockResolvedValueOnce({ data: [{ date: '2026-01-01', price: 300 }] });

    const { result } = renderHook(() => useMarketHistorical('THYAO', '2026-01-01'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.data?.length).toBe(1);
  });

  it('useFundDetail fetches fund details by code', async () => {
    (api.get as any).mockResolvedValueOnce({
      fund_code: 'AEZ',
      title: 'AEZ Fon',
      price: '12.50',
    });

    const { result } = renderHook(() => useFundDetail('AEZ'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.fund_code).toBe('AEZ');
    expect(api.get).toHaveBeenCalledWith('/market/funds/AEZ');
  });

  it('useBistDetail fetches stock details by symbol', async () => {
    (api.get as any).mockResolvedValueOnce({
      symbol: 'THYAO',
      price: '300.00',
    });

    const { result } = renderHook(() => useBistDetail('THYAO'), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.symbol).toBe('THYAO');
    expect(api.get).toHaveBeenCalledWith('/market/bist/THYAO');
  });
});
