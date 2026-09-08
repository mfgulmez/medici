import { HttpChatTransport, UIMessage } from 'ai';
import { getCookie, getCsrfToken } from './csrf';

export { getCookie, getCsrfToken };

export interface MediciChatTransportOptions {
  api?: string;
  contextTicker?: string;
  fetch?: typeof fetch;
  csrfToken?: string;
}

/**
 * Institutional Chat Transport integrating Vercel AI SDK with FastAPI SSE / Chunked agent streaming.
 * Automatically injects CSRF headers and normalizes messages.
 */
export class MediciChatTransport extends HttpChatTransport<UIMessage> {
  constructor(options: MediciChatTransportOptions = {}) {
    super({
      api: options.api || '/api/agent/chat',
      credentials: 'include',
      headers: (): Record<string, string> => {
        const token = options.csrfToken || getCsrfToken();
        const headers: Record<string, string> = {};
        if (token) {
          headers['X-CSRF-Token'] = token;
        }
        return headers;
      },
      fetch: options.fetch,
      prepareSendMessagesRequest: ({
        messages,
        body,
        headers,
      }: {
        messages: any[];
        body: any;
        headers?: any;
      }) => {
        const csrfToken = options.csrfToken || getCsrfToken();
        const reqHeaders: Record<string, string> = {};

        if (headers) {
          if (typeof (headers as any).forEach === 'function') {
            (headers as any).forEach((value: string, key: string) => {
              reqHeaders[key] = value;
            });
          } else if (typeof headers === 'object') {
            Object.assign(reqHeaders, headers);
          }
        }

        if (csrfToken) {
          reqHeaders['X-CSRF-Token'] = csrfToken;
        }

        const normalizedMessages = (messages || []).map((m: any) => {
          let textContent = m.content || '';
          if (!textContent && Array.isArray(m.parts)) {
            textContent = m.parts
              .filter((p: any) => p.type === 'text')
              .map((p: any) => p.text)
              .join('');
          }
          return {
            role: m.role || 'user',
            content: textContent,
          };
        });

        return {
          headers: reqHeaders,
          body: {
            ...body,
            messages: normalizedMessages,
            context_ticker: options.contextTicker || undefined,
          },
        };
      },
    });
  }

  processResponseStream(stream: ReadableStream<Uint8Array>): ReadableStream<any> {
    let buffer = '';
    const textDecoder = new TextDecoder();
    const reader = stream.getReader();

    return new ReadableStream({
      async start(controller) {
        controller.enqueue({ type: 'start' });
        controller.enqueue({ type: 'text-start', id: 'agent_text' });

        try {
          while (true) {
            const { done, value } = await reader.read();
            if (done) break;

            buffer += textDecoder.decode(value, { stream: true });
            const lines = buffer.split('\n');
            buffer = lines.pop() || '';

            for (const line of lines) {
              const trimmed = line.trim();
              if (!trimmed) continue;

              if (trimmed.startsWith('0:')) {
                try {
                  const text = JSON.parse(trimmed.slice(2));
                  controller.enqueue({ type: 'text-delta', id: 'agent_text', delta: text });
                } catch {
                  controller.enqueue({
                    type: 'text-delta',
                    id: 'agent_text',
                    delta: trimmed.slice(2),
                  });
                }
              } else if (trimmed.startsWith('2:')) {
                try {
                  const toolCalls = JSON.parse(trimmed.slice(2));
                  for (const tc of toolCalls) {
                    controller.enqueue({
                      type: 'tool-input-available',
                      toolCallId: tc.toolCallId || `call_${Date.now()}`,
                      toolName: tc.toolName,
                      input: tc.args || {},
                    });
                  }
                } catch (err) {
                  console.error('Failed to parse tool call chunk:', err);
                }
              } else if (trimmed.startsWith('d:')) {
                controller.enqueue({ type: 'text-end', id: 'agent_text' });
                controller.enqueue({ type: 'finish', finishReason: 'stop' });
              }
            }
          }
        } catch (err) {
          controller.error(err);
        } finally {
          controller.close();
        }
      },
    });
  }
}
