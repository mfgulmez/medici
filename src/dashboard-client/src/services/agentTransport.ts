import { HttpChatTransport, UIMessage } from 'ai';

export function getCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
  if (match) return decodeURIComponent(match[2]);
  return null;
}

export interface MediciChatTransportOptions {
  api?: string;
  contextTicker?: string;
  fetch?: typeof fetch;
}

/**
 * Institutional Chat Transport integrating Vercel AI SDK with FastAPI SSE / Chunked agent streaming.
 * Automatically injects CSRF headers and normalizes messages.
 */
export class MediciChatTransport extends HttpChatTransport<UIMessage> {
  constructor(options: MediciChatTransportOptions = {}) {
    const csrfToken = getCookie('medici_csrf');
    const headers: Record<string, string> = {};
    if (csrfToken) {
      headers['X-CSRF-Token'] = csrfToken;
    }

    super({
      api: options.api || '/api/agent/chat',
      credentials: 'include',
      headers,
      fetch: options.fetch,
      prepareSendMessagesRequest: ({ messages, body }: { messages: any[]; body: any }) => {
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
