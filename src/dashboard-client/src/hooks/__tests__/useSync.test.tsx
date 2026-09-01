import React from 'react';
import { renderHook, waitFor } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useSyncHistory, useSyncStatus, usePendingTrades } from '../useSync';
import api from '../../services/api';

vi.mock('../../services/api', () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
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

describe('useSync hooks', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('useSyncHistory queries sync log items', async () => {
    const mockHistory = [{ timestamp: '2026-01-01T10:00:00Z', source: 'MIDAS', status: 'SUCCESS' }];
    (api.get as any).mockResolvedValueOnce(mockHistory);

    const { result } = renderHook(() => useSyncHistory(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data).toEqual(mockHistory);
  });

  it('useSyncStatus queries sync status', async () => {
    const mockStatus = { is_syncing: false, source: 'MIDAS' };
    (api.get as any).mockResolvedValueOnce(mockStatus);

    const { result } = renderHook(() => useSyncStatus(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.source).toBe('MIDAS');
  });

  it('usePendingTrades queries pending trades', async () => {
    const mockPending = [{ id: 1, asset_code: 'THYAO', action: 'BUY', quantity: 100, price: 300 }];
    (api.get as any).mockResolvedValueOnce(mockPending);

    const { result } = renderHook(() => usePendingTrades(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.length).toBe(1);
  });
});
