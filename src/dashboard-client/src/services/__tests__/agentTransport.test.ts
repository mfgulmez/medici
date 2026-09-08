import { describe, it, expect, beforeEach } from 'vitest';
import { MediciChatTransport, getCookie, getCsrfToken } from '../agentTransport';
import { clearStoredCsrfToken, setStoredCsrfToken } from '../csrf';

describe('agentTransport', () => {
  beforeEach(() => {
    // Reset cookie and stored tokens
    Object.defineProperty(document, 'cookie', {
      writable: true,
      value: '',
    });
    sessionStorage.clear();
    clearStoredCsrfToken();
  });

  describe('getCookie & getCsrfToken', () => {
    it('returns null if cookie does not exist', () => {
      document.cookie = 'other=val; foo=bar';
      expect(getCookie('medici_csrf')).toBeNull();
      expect(getCsrfToken()).toBeNull();
    });

    it('extracts cookie value when present', () => {
      document.cookie = 'foo=bar; medici_csrf=test-csrf-token-123; baz=qux';
      expect(getCookie('medici_csrf')).toBe('test-csrf-token-123');
      expect(getCsrfToken()).toBe('test-csrf-token-123');
    });

    it('falls back to sessionStorage if cookie is not set', () => {
      setStoredCsrfToken('session-fallback-token');
      expect(getCookie('medici_csrf')).toBeNull();
      expect(getCsrfToken()).toBe('session-fallback-token');
    });
  });

  describe('MediciChatTransport', () => {
    it('dynamically resolves csrf header even if cookie is set after construction', () => {
      // Transport instantiated BEFORE cookie is set
      const transport = new MediciChatTransport();
      expect((transport as any).api).toBe('/api/agent/chat');

      // Cookie set afterwards
      document.cookie = 'medici_csrf=my-secret-csrf';

      const headers =
        typeof (transport as any).headers === 'function'
          ? (transport as any).headers()
          : (transport as any).headers;
      expect(headers['X-CSRF-Token']).toBe('my-secret-csrf');
    });

    it('injects X-CSRF-Token dynamically in prepareSendMessagesRequest', async () => {
      const transport = new MediciChatTransport();
      document.cookie = 'medici_csrf=live-cookie-token';

      const prepared = await (transport as any).prepareSendMessagesRequest({
        messages: [{ role: 'user', content: 'Merhaba' }],
        body: { custom: 123 },
        headers: { 'X-Custom-Header': 'medici' },
      });

      expect(prepared.headers['X-CSRF-Token']).toBe('live-cookie-token');
      expect(prepared.headers['X-Custom-Header']).toBe('medici');
      expect(prepared.body.messages).toEqual([{ role: 'user', content: 'Merhaba' }]);
      expect(prepared.body.custom).toBe(123);
    });

    it('respects explicit csrfToken option override', async () => {
      document.cookie = 'medici_csrf=ignored-cookie';
      const transport = new MediciChatTransport({ csrfToken: 'explicit-token' });

      const headers =
        typeof (transport as any).headers === 'function'
          ? (transport as any).headers()
          : (transport as any).headers;
      expect(headers['X-CSRF-Token']).toBe('explicit-token');

      const prepared = await (transport as any).prepareSendMessagesRequest({
        messages: [],
        body: {},
      });
      expect(prepared.headers['X-CSRF-Token']).toBe('explicit-token');
    });

    it('processes response stream with 0, 2, and d chunks', async () => {
      const transport = new MediciChatTransport();
      const text =
        '0:"Merhaba "\n0:"dünya!"\n2:[{"toolCallId":"c1","toolName":"get_stock_analysis","args":{"ticker":"THYAO"}}]\nd:{"finishReason":"stop"}\n';

      const sourceStream = new ReadableStream({
        start(controller) {
          controller.enqueue(new TextEncoder().encode(text));
          controller.close();
        },
      });

      const processed = transport.processResponseStream(sourceStream);
      const reader = processed.getReader();
      const chunks: any[] = [];

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        chunks.push(value);
      }

      expect(chunks.some((c) => c.type === 'start')).toBe(true);
      expect(chunks.some((c) => c.type === 'text-start')).toBe(true);
      expect(chunks.some((c) => c.type === 'text-delta' && c.delta === 'Merhaba ')).toBe(true);
      expect(chunks.some((c) => c.type === 'text-delta' && c.delta === 'dünya!')).toBe(true);
      expect(
        chunks.some(
          (c) =>
            c.type === 'tool-input-available' &&
            c.toolName === 'get_stock_analysis' &&
            c.input.ticker === 'THYAO'
        )
      ).toBe(true);
      expect(chunks.some((c) => c.type === 'text-end')).toBe(true);
      expect(chunks.some((c) => c.type === 'finish')).toBe(true);
    });
  });
});
