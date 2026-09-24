import { create } from 'zustand';
import { devtools } from 'zustand/middleware';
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
  } catch {
    // Ignore storage parse errors
  }
  return {
    user: null,
    token: null,
    isAuthenticated: false,
  };
};

export const useAuthStore = create<AuthState>()(
  devtools(
    (set) => ({
      ...getInitialState(),

      setAuth: ({ user, token }) => {
        const authData = {
          user: user || null,
          token: token || null,
          isAuthenticated: Boolean(user || token),
        };
        try {
          // HttpOnly Session Invariance: Only persist non-sensitive user profile to localStorage.
          // Token secrets are NEVER saved to localStorage.
          localStorage.setItem(
            STORAGE_KEY,
            JSON.stringify({ user: authData.user, isAuthenticated: authData.isAuthenticated })
          );
        } catch {
          // Storage unavailable
        }
        set(authData, false, 'auth/setAuth');
      },

      logout: () => {
        try {
          localStorage.removeItem(STORAGE_KEY);
        } catch {
          // Storage unavailable
        }
        set({ user: null, token: null, isAuthenticated: false }, false, 'auth/logout');
      },
    }),
    { name: 'AuthStore', enabled: Boolean(import.meta.env.DEV) }
  )
);
