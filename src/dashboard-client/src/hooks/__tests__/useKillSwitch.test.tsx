import React from 'react';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useKillSwitch } from '../useKillSwitch';
import { portfolioApi } from '../../services/api';
import { toast } from 'sonner';

vi.mock('../../services/api', () => ({
  portfolioApi: {
    getKillSwitch: vi.fn(),
    setKillSwitch: vi.fn(),
  },
}));

vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

const createWrapper = () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return ({ children }: { children: React.ReactNode }) => (
    <QueryClientProvider client={queryClient}>{children}</QueryClientProvider>
  );
};

describe('useKillSwitch hook', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('queries kill switch status and exposes isTripped', async () => {
    vi.mocked(portfolioApi.getKillSwitch).mockResolvedValueOnce({
      is_tripped: true,
      tripped_at: '2026-09-08T01:00:00Z',
      tripped_by: 'risk_officer',
      reason: 'BIST 100 circuit breaker triggered',
    } as any);

    const { result } = renderHook(() => useKillSwitch(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.isTripped).toBe(true);
    expect(result.current.killSwitchData?.reason).toBe('BIST 100 circuit breaker triggered');
  });

  it('triggers kill switch tripping mutation with toast alert', async () => {
    vi.mocked(portfolioApi.getKillSwitch).mockResolvedValueOnce({
      is_tripped: false,
    } as any);
    vi.mocked(portfolioApi.setKillSwitch).mockResolvedValueOnce({ success: true } as any);

    const { result } = renderHook(() => useKillSwitch(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    await act(async () => {
      await result.current.toggleKillSwitch(true, 'Flash crash prevention');
    });

    expect(portfolioApi.setKillSwitch).toHaveBeenCalledWith(true, 'Flash crash prevention');
    expect(toast.error).toHaveBeenCalledWith(expect.stringContaining('Acil Durum Kilidi'));
  });

  it('triggers kill switch reset mutation with toast success', async () => {
    vi.mocked(portfolioApi.getKillSwitch).mockResolvedValueOnce({
      is_tripped: true,
    } as any);
    vi.mocked(portfolioApi.setKillSwitch).mockResolvedValueOnce({ success: true } as any);

    const { result } = renderHook(() => useKillSwitch(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    await act(async () => {
      await result.current.toggleKillSwitch(false);
    });

    expect(portfolioApi.setKillSwitch).toHaveBeenCalledWith(false, undefined);
    expect(toast.success).toHaveBeenCalledWith(
      expect.stringContaining('Acil Durum Kilidi kaldırıldı')
    );
  });

  it('handles mutation errors with toast notification', async () => {
    vi.mocked(portfolioApi.getKillSwitch).mockResolvedValueOnce({
      is_tripped: false,
    } as any);
    vi.mocked(portfolioApi.setKillSwitch).mockRejectedValueOnce({
      response: { data: { detail: 'Yetkisiz işlem' } },
    });

    const { result } = renderHook(() => useKillSwitch(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));

    await act(async () => {
      try {
        await result.current.toggleKillSwitch(true);
      } catch {}
    });

    expect(toast.error).toHaveBeenCalledWith('Yetkisiz işlem');
  });
});
