import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SignalDetailModal } from '../SignalDetailModal';

describe('SignalDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
  });

  it('renders nothing when signalData is null', () => {
    const { container } = render(
      <QueryClientProvider client={queryClient}>
        <SignalDetailModal isOpen={true} onClose={() => {}} signalData={null} onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(container.firstChild).toBeNull();
  });

  it('renders BUY signal with confidence, reasons, and SR 11-7 model audit', () => {
    const onTrade = vi.fn();
    const onClose = vi.fn();

    const buySignal = {
      asset_code: 'KCHOL',
      action: 'BUY',
      confidence: 88,
      message: 'RSI aşırı satım bölgesinden yukarı kırdı',
      strategy_profile_id: 'strat_momentum_v2',
      parameter_hash: 'a1b2c3d4e5f6789012345678abcdef0123456789',
      current_price: 245.5,
      trigger_metrics: {
        RSI: 28.4,
        MACD_HIST: 1.25,
      },
      details: {
        current_price: 245.5,
        suggested_amount: '25000',
        suggested_qty: '101.83',
        reasons: ['RSI dip dönüşü', 'Hacim patlaması'],
      },
    };

    render(
      <QueryClientProvider client={queryClient}>
        <SignalDetailModal
          isOpen={true}
          onClose={onClose}
          signalData={buySignal}
          onTrade={onTrade}
        />
      </QueryClientProvider>
    );

    expect(screen.getByText('Sinyal Detayı & Analiz')).toBeInTheDocument();
    expect(screen.getByText('KCHOL')).toBeInTheDocument();
    expect(screen.getByText(/Güven Skoru: %88/i)).toBeInTheDocument();
    expect(screen.getByText('BUY')).toBeInTheDocument();

    // Trigger reasons
    expect(screen.getByText('RSI dip dönüşü')).toBeInTheDocument();
    expect(screen.getByText('Hacim patlaması')).toBeInTheDocument();

    // SR 11-7 model audit
    expect(screen.getByText(/Model Kökeni & Kriptografik Denetim İzi/i)).toBeInTheDocument();
    expect(screen.getByText('strat_momentum_v2')).toBeInTheDocument();
    expect(screen.getByText(/28.40/)).toBeInTheDocument();

    // Trade button
    const tradeBtn = screen.getByRole('button', { name: /Piyasa Emri İle Alım Yap/i });
    expect(tradeBtn).toBeInTheDocument();

    fireEvent.click(tradeBtn);
    expect(onTrade).toHaveBeenCalledWith('KCHOL', 'BUY', 245.5);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders SELL signal with danger styling and triggers onTrade', () => {
    const onTrade = vi.fn();
    const onClose = vi.fn();

    const sellSignal = {
      asset_code: 'THYAO',
      action: 'SELL',
      confidence: 75,
      message: 'Hareketli ortalama aşağı kırılımı',
      current_price: 310.0,
      details: {
        current_price: 310.0,
        suggested_amount: '15000',
      },
    };

    render(
      <QueryClientProvider client={queryClient}>
        <SignalDetailModal
          isOpen={true}
          onClose={onClose}
          signalData={sellSignal}
          onTrade={onTrade}
        />
      </QueryClientProvider>
    );

    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('SELL')).toBeInTheDocument();

    const tradeBtn = screen.getByRole('button', { name: /Piyasa Emri İle Satım Yap/i });
    expect(tradeBtn).toBeInTheDocument();

    fireEvent.click(tradeBtn);
    expect(onTrade).toHaveBeenCalledWith('THYAO', 'SELL', 310.0);
    expect(onClose).toHaveBeenCalled();
  });
});
