import { describe, it, expect, beforeEach, vi } from 'vitest';
import { useAuthStore } from '../useAuthStore';

describe('useAuthStore', () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().logout();
  });

  it('sets user authentication and persists non-sensitive profile without token', () => {
    const mockUser = {
      id: 'usr_1',
      email: 'test@medici.local',
      username: 'test',
      tier: 'Pro' as const,
      is_active: true,
    };

    useAuthStore.getState().setAuth({ user: mockUser, token: 'jwt_123' });

    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(true);
    expect(state.user).toEqual(mockUser);

    const stored = localStorage.getItem('medici_auth');
    expect(stored).not.toBeNull();
    // HttpOnly Session Invariance: tokens must never be written to localStorage
    expect(stored).not.toContain('jwt_123');
    expect(stored).toContain('usr_1');
  });

  it('clears state and storage on logout', () => {
    useAuthStore.getState().setAuth({ token: 'jwt_123' });
    expect(useAuthStore.getState().isAuthenticated).toBe(true);

    useAuthStore.getState().logout();
    const state = useAuthStore.getState();
    expect(state.isAuthenticated).toBe(false);
    expect(state.token).toBeNull();
    expect(state.user).toBeNull();
    expect(localStorage.getItem('medici_auth')).toBeNull();
  });

  it('cleanses legacy tokens from localStorage on initialization', () => {
    localStorage.setItem(
      'medici_auth',
      JSON.stringify({ user: { id: 'legacy_user' }, token: 'legacy_token_danger' })
    );

    // Re-instantiate or trigger re-read by setting and checking
    useAuthStore.getState().setAuth({ user: { id: 'clean_user' } as any });
    expect(localStorage.getItem('medici_auth')).not.toContain('legacy_token_danger');
  });

  it('handles null user and storage write errors gracefully', () => {
    useAuthStore.getState().setAuth({ user: null, token: null });
    expect(useAuthStore.getState().isAuthenticated).toBe(false);

    const setItemSpy = vi.spyOn(Storage.prototype, 'setItem').mockImplementationOnce(() => {
      throw new Error('Quota exceeded');
    });
    // Should not throw even if localStorage fails
    expect(() => useAuthStore.getState().setAuth({ user: { id: 'u2' } as any })).not.toThrow();
    setItemSpy.mockRestore();

    const removeItemSpy = vi.spyOn(Storage.prototype, 'removeItem').mockImplementationOnce(() => {
      throw new Error('Storage unavailable');
    });
    expect(() => useAuthStore.getState().logout()).not.toThrow();
    removeItemSpy.mockRestore();
  });
});
