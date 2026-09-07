import React from 'react';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import {
  useBacktestHistory,
  useBacktestResult,
  useOptimizerHistory,
  useOptimizerResult,
  useRunBacktest,
  useExportBacktest,
  useRunOptimizer,
  useCompareBacktests,
  useDeleteBacktest,
  useRenameBacktest,
  useDeleteOptimizer,
  useRenameOptimizer,
} from '../useBacktest';
import api from '../../services/api';

vi.mock('../../services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
    patch: vi.fn(),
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

describe('useBacktest hooks', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('useBacktestHistory & useOptimizerHistory fetch lists', async () => {
    (api.get as any).mockResolvedValueOnce({ results: [{ id: 'bt_1', name: 'Test BT' }] });
    (api.get as any).mockResolvedValueOnce({ results: [{ id: 'opt_1' }] });

    const { result: r1 } = renderHook(() => useBacktestHistory(), { wrapper: createWrapper() });
    await waitFor(() => expect(r1.current.isSuccess).toBe(true));

    const { result: r2 } = renderHook(() => useOptimizerHistory(), { wrapper: createWrapper() });
    await waitFor(() => expect(r2.current.isSuccess).toBe(true));
  });

  it('useBacktestResult & useOptimizerResult fetch single results', async () => {
    (api.get as any).mockResolvedValueOnce({ result: { id: 'bt_1', total_return: 24.5 } });
    (api.get as any).mockResolvedValueOnce({ result: { id: 'opt_1', score: 0.95 } });

    const { result: r1 } = renderHook(() => useBacktestResult('bt_1'), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(r1.current.isSuccess).toBe(true));

    const { result: r2 } = renderHook(() => useOptimizerResult('opt_1'), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(r2.current.isSuccess).toBe(true));
  });

  it('useBacktestResult ignores opt_ optimizer IDs to avoid 404s', () => {
    const { result } = renderHook(
      () => useBacktestResult('opt_20260901_143440_3y-BIST30-bayesian-a_bayesian_pure_alpha_s9.79'),
      { wrapper: createWrapper() }
    );

    expect(result.current.fetchStatus).toBe('idle');
    expect(api.get).not.toHaveBeenCalledWith(
      expect.stringContaining('/backtest/result/opt_20260901_143440')
    );
  });

  it('useRunBacktest & useRunOptimizer execute mutations', async () => {
    (api.post as any).mockResolvedValueOnce({ id: 'bt_new' });
    (api.post as any).mockResolvedValueOnce({ id: 'opt_new' });

    const { result: r1 } = renderHook(() => useRunBacktest(), { wrapper: createWrapper() });
    await act(async () => {
      await r1.current.mutateAsync({ strategy: 'trend' });
    });

    const { result: r2 } = renderHook(() => useRunOptimizer(), { wrapper: createWrapper() });
    await act(async () => {
      await r2.current.mutateAsync({ objective: 'sharpe' });
    });
  });

  it('useDeleteBacktest, useRenameBacktest, useDeleteOptimizer, useRenameOptimizer mutate items', async () => {
    (api.delete as any).mockResolvedValue({ success: true });
    (api.patch as any).mockResolvedValue({ success: true });

    const { result: delBt } = renderHook(() => useDeleteBacktest(), { wrapper: createWrapper() });
    await act(async () => {
      await delBt.current.mutateAsync('bt_1');
    });

    const { result: renBt } = renderHook(() => useRenameBacktest(), { wrapper: createWrapper() });
    await act(async () => {
      await renBt.current.mutateAsync({ resultId: 'bt_1', label: 'Renamed' });
    });

    const { result: delOpt } = renderHook(() => useDeleteOptimizer(), {
      wrapper: createWrapper(),
    });
    await act(async () => {
      await delOpt.current.mutateAsync('opt_1');
    });

    const { result: renOpt } = renderHook(() => useRenameOptimizer(), {
      wrapper: createWrapper(),
    });
    await act(async () => {
      await renOpt.current.mutateAsync({ resultId: 'opt_1', label: 'Renamed Opt' });
    });
  });

  it('useExportBacktest posts export payload with responseType blob', async () => {
    (api.post as any).mockResolvedValueOnce(new Blob());
    const { result } = renderHook(() => useExportBacktest(), { wrapper: createWrapper() });
    await act(async () => {
      await result.current.mutateAsync({ id: 'bt_1' });
    });
    expect(api.post).toHaveBeenCalledWith(
      '/backtest/export/csv',
      { id: 'bt_1' },
      { responseType: 'blob' }
    );
  });

  it('useCompareBacktests fetches comparison data when ids provided', async () => {
    (api.get as any).mockResolvedValueOnce({ comparison: { diff: 1.5 } });
    const { result } = renderHook(() => useCompareBacktests('bt_1', 'bt_2'), {
      wrapper: createWrapper(),
    });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.diff).toBe(1.5);
  });

  it('deduplicates history handling non-array, missing ids, and duplicates', async () => {
    (api.get as any).mockResolvedValueOnce([
      { id: '1', val: 'a' },
      { id: '1', val: 'duplicate' },
      { val: 'no-id' },
    ]);
    const { result } = renderHook(() => useBacktestHistory(), { wrapper: createWrapper() });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toHaveLength(2);
  });
});
