import { describe, it, expect, beforeEach } from 'vitest';
import { useAuthStore } from '../useAuthStore';

describe('useAuthStore', () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().logout();
  });

  it('sets user authentication and persists to localStorage', () => {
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
    expect(state.token).toBe('jwt_123');
    expect(state.user).toEqual(mockUser);

    expect(localStorage.getItem('medici_auth')).toContain('jwt_123');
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
});
