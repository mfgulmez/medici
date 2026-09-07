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
    if (typeof localStorage !== 'undefined') {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        // Cleanse any legacy stored token from localStorage to prevent XSS exposure
        if (parsed.token) {
          delete parsed.token;
          try {
            localStorage.setItem(
              STORAGE_KEY,
              JSON.stringify({ user: parsed.user || null, isAuthenticated: Boolean(parsed.user) })
            );
          } catch {
            // ignore
          }
        }
        return {
          user: parsed.user || null,
          token: null, // HttpOnly Session Invariance: tokens are never stored on client
          isAuthenticated: Boolean(parsed.user || parsed.isAuthenticated),
        };
      }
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
    const authData = {
      user: user || null,
      token: token || null,
      isAuthenticated: Boolean(user || token),
    };
    try {
      if (typeof localStorage !== 'undefined') {
        localStorage.setItem(
          STORAGE_KEY,
          JSON.stringify({ user: authData.user, isAuthenticated: authData.isAuthenticated })
        );
      }
    } catch {
      // Storage unavailable
    }
    set(authData);
  },

  logout: () => {
    try {
      if (typeof localStorage !== 'undefined') {
        localStorage.removeItem(STORAGE_KEY);
      }
    } catch {
      // Storage unavailable
    }
    set({ user: null, token: null, isAuthenticated: false });
  },
}));
