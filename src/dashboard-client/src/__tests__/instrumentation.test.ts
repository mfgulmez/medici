import { describe, it, expect, vi, beforeEach } from 'vitest';
import * as Sentry from '@sentry/react';
import { initInstrumentation } from '../instrumentation';

vi.mock('@sentry/react', () => ({
  init: vi.fn(),
  browserTracingIntegration: vi.fn(() => ({ name: 'BrowserTracing' })),
  replayIntegration: vi.fn((opts) => ({ name: 'Replay', opts })),
  captureException: vi.fn(),
}));

describe('Instrumentation Telemetry', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('does not initialize Sentry when no DSN is provided', () => {
    initInstrumentation('');
    expect(Sentry.init).not.toHaveBeenCalled();
  });

  it('initializes Sentry when DSN is provided', () => {
    initInstrumentation('https://mock@sentry.io/12345');
    expect(Sentry.init).toHaveBeenCalledTimes(1);

    const callArgs = vi.mocked(Sentry.init).mock.calls[0][0];
    expect(callArgs?.dsn).toBe('https://mock@sentry.io/12345');
    expect(callArgs?.replaysOnErrorSampleRate).toBe(1.0);
    expect(Sentry.browserTracingIntegration).toHaveBeenCalled();
    expect(Sentry.replayIntegration).toHaveBeenCalledWith(
      expect.objectContaining({
        maskAllText: true,
        blockAllMedia: true,
      })
    );
  });

  it('beforeSend sanitizes sensitive authentication and CSRF headers', () => {
    initInstrumentation('https://mock@sentry.io/12345');
    const callArgs = vi.mocked(Sentry.init).mock.calls[0][0];
    expect(callArgs?.beforeSend).toBeDefined();

    if (callArgs?.beforeSend) {
      const mockEvent = {
        request: {
          headers: {
            Authorization: 'Bearer test-secret-token',
            'X-CSRF-Token': 'csrf-token-123',
            Cookie: 'medici_session=secret-session-id',
            'Content-Type': 'application/json',
            'User-Agent': 'Vitest',
          },
        },
      };

      const sanitized = callArgs.beforeSend(mockEvent as any, {}) as any;
      expect(sanitized).toBeDefined();
      expect(sanitized?.request?.headers?.['Authorization']).toBeUndefined();
      expect(sanitized?.request?.headers?.['X-CSRF-Token']).toBeUndefined();
      expect(sanitized?.request?.headers?.['Cookie']).toBeUndefined();
      expect(sanitized?.request?.headers?.['Content-Type']).toBe('application/json');
      expect(sanitized?.request?.headers?.['User-Agent']).toBe('Vitest');
    }
  });

  it('beforeSend safely handles event without request or headers', () => {
    initInstrumentation('https://mock@sentry.io/12345');
    const callArgs = vi.mocked(Sentry.init).mock.calls[0][0];

    if (callArgs?.beforeSend) {
      const mockEvent = { message: 'Widget crashed' };
      const sanitized = callArgs.beforeSend(mockEvent as any, {});
      expect(sanitized).toEqual(mockEvent);
    }
  });
});
