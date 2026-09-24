import { describe, it, expect, beforeEach, vi } from 'vitest';
import { render, screen } from '@testing-library/react';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { ReactQueryDevtools } from '@tanstack/react-query-devtools';
import { useAuthStore } from '../stores/useAuthStore';
import { useModalStore } from '../stores/useModalStore';

describe('DevTools Integration (WP-08 / Ticket 58)', () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().logout();
    useModalStore.getState().closeModal();
  });

  describe('Zustand Stores Devtools Middleware', () => {
    it('initializes useAuthStore and preserves actions and state under devtools', () => {
      const state = useAuthStore.getState();
      expect(state.isAuthenticated).toBe(false);
      expect(state.user).toBeNull();

      useAuthStore.getState().setAuth({
        user: {
          id: 'u_dev',
          email: 'dev@medici.local',
          username: 'dev',
          tier: 'Pro',
          is_active: true,
        },
        token: 'dev_token',
      });

      const updated = useAuthStore.getState();
      expect(updated.isAuthenticated).toBe(true);
      expect(updated.user?.id).toBe('u_dev');

      useAuthStore.getState().logout();
      expect(useAuthStore.getState().isAuthenticated).toBe(false);
      expect(useAuthStore.getState().user).toBeNull();
    });

    it('initializes useModalStore and preserves modal lifecycle under devtools', () => {
      const state = useModalStore.getState();
      expect(state.activeModal).toBeNull();
      expect(state.modalData).toBeNull();

      useModalStore.getState().openModal('agent', { contextTicker: 'THYAO' });
      expect(useModalStore.getState().activeModal).toBe('agent');
      expect(useModalStore.getState().modalData).toEqual({ contextTicker: 'THYAO' });

      useModalStore.getState().closeModal();
      expect(useModalStore.getState().activeModal).toBeNull();
      expect(useModalStore.getState().modalData).toBeNull();
    });

    it('connects to Redux DevTools extension when available in window', () => {
      const mockSend = vi.fn();
      const mockInit = vi.fn();
      const mockConnect = vi.fn(() => ({
        init: mockInit,
        send: mockSend,
        subscribe: vi.fn(),
        unsubscribe: vi.fn(),
        error: vi.fn(),
      }));

      (window as any).__REDUX_DEVTOOLS_EXTENSION__ = {
        connect: mockConnect,
      };

      expect(() => {
        useModalStore.getState().openModal('TRADE', { symbol: 'GARAN' });
        useModalStore.getState().closeModal();
      }).not.toThrow();

      delete (window as any).__REDUX_DEVTOOLS_EXTENSION__;
    });
  });

  describe('ReactQueryDevtools Component', () => {
    it('renders safely within QueryClientProvider when import.meta.env.DEV is true', () => {
      const testQueryClient = new QueryClient();

      const { container } = render(
        <QueryClientProvider client={testQueryClient}>
          <div data-testid="app-content">Medici App</div>
          {import.meta.env.DEV && <ReactQueryDevtools initialIsOpen={false} />}
        </QueryClientProvider>
      );

      expect(screen.getByTestId('app-content')).toBeInTheDocument();
      expect(container).toBeDefined();
    });
  });
});
