import { create } from 'zustand';
import type { User } from '../types/auth';

export interface AuthState {
  user: User | null;
  token: string | null;
  isAuthenticated: boolean;
  setAuth: (payload: { user?: User | null; token?: string | null }) => void;
  logout: () => void;
}

const STORAGE_KEY = 'medici_auth';

const getInitialState = (): Pick<AuthState, 'user' | 'token' | 'isAuthenticated'> => {
  try {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (saved) {
      const parsed = JSON.parse(saved);
      return {
        user: parsed.user || null,
        token: parsed.token || null,
        isAuthenticated: Boolean(parsed.token || parsed.user),
      };
    }
  } catch {
    // Ignore storage parse errors
  }
  return {
    user: null,
    token: null,
    isAuthenticated: false,
  };
};

export const useAuthStore = create<AuthState>((set) => ({
  ...getInitialState(),

  setAuth: ({ user, token }) => {
    const authData = { user: user || null, token: token || null, isAuthenticated: true };
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({ user: authData.user, token: authData.token })
      );
    } catch {
      // Storage unavailable
    }
    set(authData);
  },

  logout: () => {
    try {
      localStorage.removeItem(STORAGE_KEY);
    } catch {
      // Storage unavailable
    }
    set({ user: null, token: null, isAuthenticated: false });
  },
}));
