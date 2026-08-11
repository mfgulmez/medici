import { create } from 'zustand';

const STORAGE_KEY = 'medici_auth';

const getInitialState = () => {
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

export const useAuthStore = create((set) => ({
  ...getInitialState(),

  setAuth: ({ user, token }) => {
    const authData = { user: user || null, token: token || null, isAuthenticated: true };
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify({ user: authData.user, token: authData.token }));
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
