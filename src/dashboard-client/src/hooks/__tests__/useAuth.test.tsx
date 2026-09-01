import React from 'react';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useCurrentUser, useLogin, useLogout } from '../useAuth';
import api from '../../services/api';
import { useAuthStore } from '../../stores/useAuthStore';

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

describe('useAuth hook', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    useAuthStore.getState().logout();
  });

  it('useCurrentUser fetches authenticated profile', async () => {
    useAuthStore.getState().setAuth({ token: 'mock-token' });
    (api.get as any).mockResolvedValueOnce({
      user: { id: 'usr_1', email: 'test@medici.local', tier: 'free' },
    });

    const { result } = renderHook(() => useCurrentUser(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.data?.email).toBe('test@medici.local');
  });

  it('useLogin mutates credentials and updates store', async () => {
    (api.post as any).mockResolvedValueOnce({
      token: 'jwt-success',
      user: { id: 'u1', email: 'a@b.com' },
    });

    const { result } = renderHook(() => useLogin(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({ username: 'investor', password: 'secret' });
    });

    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect(useAuthStore.getState().token).toBe('jwt-success');
  });

  it('useLogout clears store and cache', async () => {
    useAuthStore.getState().setAuth({ token: 'jwt-1' });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);

    const { result } = renderHook(() => useLogout(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync();
    });

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
