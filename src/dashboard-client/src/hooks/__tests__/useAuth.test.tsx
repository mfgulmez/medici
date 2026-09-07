import React from 'react';
import { renderHook, waitFor, act } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { useCurrentUser, useLogin, useRegister, useLogout } from '../useAuth';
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
      mutations: { retry: false },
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

  it('useCurrentUser clears auth on 401 response', async () => {
    useAuthStore.getState().setAuth({ token: 'mock-token' });
    (api.get as any).mockRejectedValueOnce({
      response: { status: 401 },
    });

    const { result } = renderHook(() => useCurrentUser(), {
      wrapper: createWrapper(),
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(useAuthStore.getState().isAuthenticated).toBe(false);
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

  it('useLogin falls back to /login on 404 and uses fallback user', async () => {
    (api.post as any)
      .mockRejectedValueOnce({ response: { status: 404 } })
      .mockResolvedValueOnce({ token: 'token-only' });

    const { result } = renderHook(() => useLogin(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({ username: 'investor', password: 'secret' });
    });

    expect(api.post).toHaveBeenCalledWith('/login', { password: 'secret' });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect((useAuthStore.getState().user as any)?.name).toBe('Kullanıcı');
  });

  it('useLogin handles errors with detail and message', async () => {
    (api.post as any).mockRejectedValueOnce({
      response: { data: { detail: 'Geçersiz şifre' } },
    });

    const { result } = renderHook(() => useLogin(), {
      wrapper: createWrapper(),
    });

    act(() => {
      result.current.mutate({ username: 'investor', password: 'wrong' });
    });

    await waitFor(() => expect(result.current.isError).toBe(true));
  });

  it('useRegister successfully registers and updates store', async () => {
    (api.post as any).mockResolvedValueOnce({
      user: { name: 'Yeni Kullanıcı' },
      token: 'token-reg',
    });

    const { result } = renderHook(() => useRegister(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({
        username: 'newuser',
        email: 'new@medici.local',
        password: 'secret',
        confirm_password: 'secret',
      });
    });

    expect(useAuthStore.getState().isAuthenticated).toBe(true);
  });

  it('useRegister handles 404 fallback and general errors', async () => {
    (api.post as any).mockRejectedValueOnce({ response: { status: 404 } });

    const { result } = renderHook(() => useRegister(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync({
        username: 'fallbackuser',
        email: 'fb@medici.local',
        password: 'secret',
        confirm_password: 'secret',
      });
    });

    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    expect((useAuthStore.getState().user as any)?.name).toBe('fallbackuser');
  });

  it('useLogout clears store even when api fails', async () => {
    useAuthStore.getState().setAuth({ token: 'jwt-1' });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);
    (api.post as any).mockRejectedValueOnce(new Error('Network error'));

    const { result } = renderHook(() => useLogout(), {
      wrapper: createWrapper(),
    });

    await act(async () => {
      await result.current.mutateAsync();
    });

    expect(useAuthStore.getState().isAuthenticated).toBe(false);
  });
});
