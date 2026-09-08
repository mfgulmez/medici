import { describe, it, expect, beforeEach } from 'vitest';
import { MediciChatTransport, getCookie } from '../agentTransport';

describe('agentTransport', () => {
  beforeEach(() => {
    // Reset cookie
    Object.defineProperty(document, 'cookie', {
      writable: true,
      value: '',
    });
  });

  describe('getCookie', () => {
    it('returns null if cookie does not exist', () => {
      document.cookie = 'other=val; foo=bar';
      expect(getCookie('medici_csrf')).toBeNull();
    });

    it('extracts cookie value when present', () => {
      document.cookie = 'foo=bar; medici_csrf=test-csrf-token-123; baz=qux';
      expect(getCookie('medici_csrf')).toBe('test-csrf-token-123');
    });
  });

  describe('MediciChatTransport', () => {
    it('initializes with default api route and csrf header', () => {
      document.cookie = 'medici_csrf=my-secret-csrf';
      const transport = new MediciChatTransport();
      expect((transport as any).api).toBe('/api/agent/chat');
      expect((transport as any).headers['X-CSRF-Token']).toBe('my-secret-csrf');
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
