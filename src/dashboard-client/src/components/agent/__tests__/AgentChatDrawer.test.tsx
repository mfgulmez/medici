import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { AgentChatDrawer } from '../AgentChatDrawer';

const mockSendMessage = vi.fn();
const mockStop = vi.fn();

let mockChatState = {
  messages: [] as any[],
  status: 'ready' as string,
  error: undefined as any,
  sendMessage: mockSendMessage,
  stop: mockStop,
};

vi.mock('@ai-sdk/react', () => ({
  useChat: () => mockChatState,
}));

vi.mock('react-i18next', () => ({
  useTranslation: () => ({
    t: (key: string, fallback: string) => fallback,
    i18n: { language: 'tr' },
  }),
}));

describe('AgentChatDrawer', () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockChatState = {
      messages: [],
      status: 'ready',
      error: undefined,
      sendMessage: mockSendMessage,
      stop: mockStop,
    };
  });

  it('does not render dialog content when isOpen is false', () => {
    render(<AgentChatDrawer isOpen={false} onClose={vi.fn()} />);
    expect(screen.queryByText(/Medici AI Asistan/i)).not.toBeInTheDocument();
  });

  it('renders drawer header, empty state chips, and input when isOpen is true', () => {
    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    expect(screen.getByRole('heading', { name: /Medici AI Asistan/i })).toBeInTheDocument();
    expect(screen.getByText(/Nasıl yardımcı olabilirim\?/i)).toBeInTheDocument();
    expect(screen.getByText(/THYAO Teknik Analiz/i)).toBeInTheDocument();
    expect(screen.getByText(/Portföy Dağılımı/i)).toBeInTheDocument();
    expect(screen.getByPlaceholderText(/Bir hisse veya soru sorun/i)).toBeInTheDocument();
  });

  it('sends prompt when quick chip is clicked', async () => {
    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    const chip = screen.getByText(/THYAO Teknik Analiz/i);
    fireEvent.click(chip);

    expect(mockSendMessage).toHaveBeenCalledWith({ text: 'THYAO Teknik Analiz' });
  });

  it('submits text query via form input', async () => {
    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    const input = screen.getByPlaceholderText(/Bir hisse veya soru sorun/i);
    fireEvent.change(input, { target: { value: 'BIMAS analiz et' } });

    const sendBtn = screen.getByRole('button', { name: /Gönder/i });
    fireEvent.click(sendBtn);

    expect(mockSendMessage).toHaveBeenCalledWith({ text: 'BIMAS analiz et' });
  });

  it('calls onClose when close button is clicked', () => {
    const onClose = vi.fn();
    render(<AgentChatDrawer isOpen={true} onClose={onClose} />);

    const closeBtn = screen.getByTestId('agent-drawer-close-btn');
    fireEvent.click(closeBtn);

    expect(onClose).toHaveBeenCalledTimes(1);
  });

  it('renders messages, tool card, and proposed action card', () => {
    mockChatState.messages = [
      {
        id: 'msg-1',
        role: 'user',
        content: 'THYAO teknik analiz et',
      },
      {
        id: 'msg-2',
        role: 'assistant',
        content:
          'THYAO RSI 32.4 ile aşırı satım bölgesinde.\n[PROPOSED_ACTION: {"action": "BUY", "ticker": "THYAO", "quantity": 10, "price": 285.5, "amount": 2855, "reason": "Kelly Kriteri desteği"}]',
        parts: [
          {
            type: 'text',
            text: 'THYAO RSI 32.4 ile aşırı satım bölgesinde.\n[PROPOSED_ACTION: {"action": "BUY", "ticker": "THYAO", "quantity": 10, "price": 285.5, "amount": 2855, "reason": "Kelly Kriteri desteği"}]',
          },
          {
            type: 'tool-get_stock_analysis',
            toolCallId: 'call_123',
            state: 'output-available',
            input: { ticker: 'THYAO' },
          },
        ],
      },
    ];

    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    expect(screen.getByText('THYAO teknik analiz et')).toBeInTheDocument();
    expect(screen.getByText(/Teknik Analiz Tamamlandı/i)).toBeInTheDocument();
    expect(screen.getByTestId('proposed-action-card')).toBeInTheDocument();
    expect(screen.getByText(/Alım Emri Önerisi: THYAO/i)).toBeInTheDocument();
  });

  it('renders error banner when error occurs', () => {
    mockChatState.error = new Error('Günlük AI sorgu kotanız doldu.');
    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    expect(screen.getByText(/Günlük AI sorgu kotanız doldu/i)).toBeInTheDocument();
  });

  it('shows stop button when streaming and triggers stop', () => {
    mockChatState.status = 'streaming';
    render(<AgentChatDrawer isOpen={true} onClose={vi.fn()} />);

    const stopBtn = screen.getByRole('button', { name: /Durdur/i });
    expect(stopBtn).toBeInTheDocument();

    fireEvent.click(stopBtn);
    expect(mockStop).toHaveBeenCalledTimes(1);
  });
});
