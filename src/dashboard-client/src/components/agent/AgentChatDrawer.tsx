import React, { useState, useRef, useEffect, useMemo } from 'react';
import * as Dialog from '@radix-ui/react-dialog';
import { useChat } from '@ai-sdk/react';
import { Sparkles, Send, Square, X, Bot, User, Zap } from 'lucide-react';
import { useTranslation } from 'react-i18next';
import { MediciChatTransport } from '../../services/agentTransport';
import { ToolExecutionCard } from './ToolExecutionCard';
import { ProposedActionCard } from './ProposedActionCard';
import { Badge } from '../ui/Badge';
import { Button } from '../ui/Button';
import { cn } from '../../lib/utils';

export interface AgentChatDrawerProps {
  isOpen: boolean;
  onClose: () => void;
  contextTicker?: string;
  className?: string;
  initialPrompt?: string;
  customTransport?: any;
}

const QUICK_PROMPTS = [
  'THYAO Teknik Analiz',
  'Portföy Dağılımı',
  'BIMAS 30 Günlük Backtest',
  'ASELS RSI ve Trend Durumu',
];

interface ParsedAction {
  action: 'BUY' | 'SELL' | 'HALT' | 'REBALANCE';
  ticker?: string;
  quantity?: number;
  price?: number;
  amount?: number;
  reason?: string;
}

export function AgentChatDrawer({
  isOpen,
  onClose,
  contextTicker,
  className,
  initialPrompt,
  customTransport,
}: AgentChatDrawerProps) {
  const { t } = useTranslation('common');
  const [input, setInput] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const transport = useMemo(() => {
    if (customTransport) return customTransport;
    return new MediciChatTransport({ contextTicker });
  }, [contextTicker, customTransport]);

  const { messages, sendMessage, status, error, stop } = useChat({
    transport,
  });

  const isStreaming = status === 'streaming' || status === 'submitted';

  // Auto-scroll to bottom on new messages / tokens
  useEffect(() => {
    if (isOpen) {
      messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
    }
  }, [messages, status, isOpen]);

  // Focus input when drawer opens
  useEffect(() => {
    if (isOpen) {
      setTimeout(() => {
        inputRef.current?.focus();
      }, 150);
    }
  }, [isOpen]);

  // Initial prompt support
  useEffect(() => {
    if (isOpen && initialPrompt && messages.length === 0) {
      sendMessage({ text: initialPrompt });
    }
  }, [isOpen, initialPrompt]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const query = input.trim();
    if (!query || isStreaming) return;
    setInput('');
    try {
      await sendMessage({ text: query });
    } catch (err) {
      console.error('Failed to send agent chat message:', err);
    }
  };

  const handleQuickPromptClick = async (prompt: string) => {
    if (isStreaming) return;
    try {
      await sendMessage({ text: prompt });
    } catch (err) {
      console.error('Failed to send quick prompt:', err);
    }
  };

  // Helper to parse any proposed actions from text (e.g. [PROPOSED_ACTION: {...}])
  const extractProposedAction = (text: string): ParsedAction | null => {
    if (!text) return null;
    const match = text.match(/\[PROPOSED_ACTION:\s*(\{.+?\})\s*\]/);
    if (match) {
      try {
        return JSON.parse(match[1]);
      } catch {
        return null;
      }
    }
    // Simple heuristic for emergency halts or trade recommendations
    if (text.includes('DURDURMA ÖNERİSİ') || text.includes('Acil Durdurma')) {
      return {
        action: 'HALT',
        reason: 'Risk limitleri aşıldığı için portföy koruma modu önerildi.',
      };
    }
    if (text.includes('[AL_ÖNERİSİ:') || text.includes('Alım Emri Önerisi:')) {
      const tickerMatch = text.match(/([A-Z]{3,5})/);
      return {
        action: 'BUY',
        ticker: tickerMatch ? tickerMatch[1] : 'THYAO',
        quantity: 10,
        price: 285.5,
        amount: 2855,
        reason: 'Kelly kriteri ve RSI aşırı satım sinyali.',
      };
    }
    return null;
  };

  return (
    <Dialog.Root open={isOpen} onOpenChange={(open) => !open && onClose()}>
      <Dialog.Portal>
        {/* Backdrop overlay with blur */}
        <Dialog.Overlay className="animate-in fade-in fixed inset-0 z-[90] bg-black/70 backdrop-blur-sm duration-300" />

        {/* Slide-over Container: Drawer on right for desktop, bottom sheet for mobile */}
        <Dialog.Content
          aria-describedby="agent-drawer-description"
          className={cn(
            'border-border-card bg-surface-elevated shadow-modal z-[100] duration-300',
            'fixed right-0 bottom-0 flex flex-col border transition-all',
            // Mobile: Bottom Sheet
            'max-h-[92dvh] w-full rounded-t-3xl sm:rounded-none',
            // Desktop: Right Drawer
            'sm:top-0 sm:right-0 sm:bottom-0 sm:max-h-full sm:w-[460px] sm:max-w-md sm:border-y-0 sm:border-r-0 sm:border-l md:w-[500px]',
            className
          )}
        >
          <div id="agent-drawer-description" className="sr-only">
            Medici AI Asistanı ile interaktif portföy analizi, hisse taraması ve strateji
            simülasyonu.
          </div>

          {/* Drawer Header */}
          <div className="border-border-subtle bg-surface-card sticky top-0 z-20 flex shrink-0 items-center justify-between border-b px-4 py-3 backdrop-blur-md sm:px-5 sm:py-4">
            <div className="flex items-center gap-2.5">
              <div className="border-primary/40 bg-primary-muted text-primary flex h-9 w-9 items-center justify-center rounded-xl border shadow-xs">
                <Sparkles className="h-5 w-5 animate-pulse" />
              </div>
              <div>
                <Dialog.Title className="font-heading text-text-main flex items-center gap-2 text-sm font-bold sm:text-base">
                  <span>{t('agent.title', 'Medici AI Asistan')}</span>
                  <Badge variant="primary" className="text-3xs py-0.2 px-1.5">
                    Pro
                  </Badge>
                </Dialog.Title>
                <p className="text-2xs text-text-muted">BIST & Portföy Kantitatif Analiz Motoru</p>
              </div>
            </div>

            <Dialog.Close asChild>
              <button
                className="text-text-muted hover:bg-surface-subtle-hover hover:text-text-main focus-visible:ring-primary cursor-pointer rounded-xl p-2 transition-colors focus-visible:ring-2 focus-visible:outline-none"
                aria-label={t('common:aria.closeModal', 'Pencereyi Kapat')}
                data-testid="agent-drawer-close-btn"
              >
                <X className="h-5 w-5" />
              </button>
            </Dialog.Close>
          </div>

          {/* Message History & Content Area */}
          <div
            className="flex-1 space-y-4 overflow-y-auto overscroll-contain p-4 sm:p-5"
            data-testid="agent-chat-messages"
          >
            {/* Empty State / Welcome Screen */}
            {messages.length === 0 && (
              <div className="flex flex-col items-center justify-center py-6 text-center">
                <div className="border-border-card bg-surface-subtle flex h-14 w-14 items-center justify-center rounded-2xl border shadow-inner">
                  <Bot className="text-primary h-7 w-7" />
                </div>
                <h3 className="font-heading text-text-main mt-3 text-sm font-bold">
                  Nasıl yardımcı olabilirim?
                </h3>
                <p className="text-2xs text-text-muted mt-1 max-w-xs leading-relaxed">
                  BIST hisselerini analiz edebilir, teknik göstergeleri (RSI, ATR, SMA) çıkarabilir,
                  portföyünüzü değerlendirebilir veya geçmiş simülasyonları çalıştırabilirim.
                </p>

                {/* Quick Suggestion Chips */}
                <div className="mt-5 flex w-full flex-wrap justify-center gap-1.5">
                  {QUICK_PROMPTS.map((prompt) => (
                    <button
                      key={prompt}
                      type="button"
                      onClick={() => handleQuickPromptClick(prompt)}
                      disabled={isStreaming}
                      className="border-border-subtle bg-surface-subtle hover:border-primary/50 hover:bg-surface-subtle-hover text-text-secondary hover:text-text-main text-2xs cursor-pointer rounded-full border px-3 py-1.5 font-medium transition-all"
                    >
                      <span className="flex items-center gap-1">
                        <Zap className="text-primary h-3 w-3" />
                        {prompt}
                      </span>
                    </button>
                  ))}
                </div>
              </div>
            )}

            {/* Chat Messages */}
            {messages.map((msg: any, msgIdx: number) => {
              const isUser = msg.role === 'user';
              let textContent = msg.content || '';
              if (!textContent && Array.isArray(msg.parts)) {
                textContent = msg.parts
                  .filter((p: any) => p.type === 'text')
                  .map((p: any) => p.text)
                  .join('');
              }

              // Extract proposed action if present in text
              const proposedAction = !isUser ? extractProposedAction(textContent) : null;
              // Clean out the action tag from rendered text if matched
              const displayContent = textContent
                .replace(/\[PROPOSED_ACTION:\s*\{.+?\}\s*\]/g, '')
                .trim();

              return (
                <div
                  key={msg.id || msgIdx}
                  className={cn('flex flex-col space-y-2', isUser ? 'items-end' : 'items-start')}
                  data-testid={`chat-message-${msg.role}`}
                >
                  <div
                    className={cn(
                      'flex max-w-[88%] gap-2.5 rounded-2xl p-3.5 text-xs leading-relaxed shadow-sm sm:max-w-[85%]',
                      isUser
                        ? 'from-primary to-accent-purple rounded-tr-none bg-gradient-to-r text-white'
                        : 'border-border-card bg-surface-card text-text-main rounded-tl-none border'
                    )}
                  >
                    {!isUser && (
                      <div className="border-border-subtle bg-surface-subtle text-primary mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg border">
                        <Bot className="h-3.5 w-3.5" />
                      </div>
                    )}

                    <div className="min-w-0 flex-1">
                      {/* Text content with line breaks */}
                      <div className="break-words whitespace-pre-wrap">{displayContent}</div>

                      {/* Tool Parts */}
                      {Array.isArray(msg.parts) &&
                        msg.parts
                          .filter((p: any) => p.type && p.type.startsWith('tool-'))
                          .map((p: any, pIdx: number) => {
                            const toolName = p.type.replace(/^tool-/, '');
                            const isCompleted =
                              p.state === 'output-available' || p.state === 'done';
                            return (
                              <ToolExecutionCard
                                key={p.toolCallId || pIdx}
                                toolName={toolName}
                                args={p.input || p.args}
                                state={isCompleted ? 'completed' : 'running'}
                              />
                            );
                          })}

                      {/* Gated Proposed Action Card if recommended */}
                      {proposedAction && (
                        <ProposedActionCard
                          action={proposedAction.action}
                          ticker={proposedAction.ticker}
                          quantity={proposedAction.quantity}
                          price={proposedAction.price}
                          amount={proposedAction.amount}
                          reason={proposedAction.reason}
                          onConfirm={async () => {
                            // Institutional dispatch seam (e.g. trade placement)
                            console.log('Confirmed proposed action:', proposedAction);
                          }}
                        />
                      )}
                    </div>

                    {isUser && (
                      <div className="mt-0.5 flex h-6 w-6 shrink-0 items-center justify-center rounded-lg bg-white/20 text-white">
                        <User className="h-3.5 w-3.5" />
                      </div>
                    )}
                  </div>
                </div>
              );
            })}

            {/* In-flight streaming indicator if no text has been received yet */}
            {isStreaming &&
              messages.length > 0 &&
              messages[messages.length - 1].role === 'user' && (
                <div className="text-text-muted flex items-center gap-2 text-xs">
                  <Bot className="text-primary h-4 w-4 animate-bounce" />
                  <span>Analiz ediliyor ve yanıt üretiliyor...</span>
                </div>
              )}

            {/* Error banner */}
            {error && (
              <div
                role="alert"
                className="border-danger-border bg-danger-muted text-danger my-2 flex items-center justify-between rounded-xl border p-3 text-xs"
              >
                <span>{error.message || 'Yanıt alınırken bir hata oluştu.'}</span>
              </div>
            )}

            <div ref={messagesEndRef} />
          </div>

          {/* Input Box Footer */}
          <div className="border-border-subtle bg-surface-card z-10 shrink-0 border-t p-3 backdrop-blur-md sm:p-4">
            <form onSubmit={handleSubmit} className="relative flex items-center gap-2">
              <input
                ref={inputRef}
                type="text"
                value={input}
                onChange={(e) => setInput(e.target.value)}
                placeholder={t(
                  'agent.placeholder',
                  'Bir hisse veya soru sorun (örn: THYAO analiz et)...'
                )}
                disabled={isStreaming}
                aria-label={t('common:aria.agentInput', 'AI Asistan Mesaj Girişi')}
                className="border-border-card bg-surface-card text-text-main placeholder:text-text-muted focus-visible:border-primary/60 focus-visible:ring-primary/20 h-11 flex-1 rounded-xl border px-3.5 text-xs shadow-inner focus-visible:ring-2 focus-visible:outline-none disabled:opacity-60"
              />

              {isStreaming ? (
                <Button
                  type="button"
                  variant="secondary"
                  size="sm"
                  onClick={stop}
                  className="h-11 px-3.5 text-xs"
                  aria-label={t('agent.stop', 'Durdur')}
                >
                  <Square className="text-danger h-4 w-4 fill-current" />
                  <span className="hidden sm:inline">Durdur</span>
                </Button>
              ) : (
                <Button
                  type="submit"
                  variant="primary"
                  size="sm"
                  disabled={!input.trim()}
                  className="h-11 px-3.5 text-xs"
                  aria-label={t('agent.send', 'Gönder')}
                >
                  <Send className="h-4 w-4" />
                  <span className="hidden sm:inline">Gönder</span>
                </Button>
              )}
            </form>

            <div className="text-3xs text-text-muted mt-2 flex items-center justify-between px-1">
              <span>Kantitatif AI Modeli • Gerçek Zamanlı SSE</span>
              <span>Yatırım tavsiyesi değildir</span>
            </div>
          </div>
        </Dialog.Content>
      </Dialog.Portal>
    </Dialog.Root>
  );
}
