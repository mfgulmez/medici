import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { ProposedActionCard } from '../ProposedActionCard';

describe('ProposedActionCard', () => {
  it('renders BUY action card with details', () => {
    const onConfirm = vi.fn();
    render(
      <ProposedActionCard
        action="BUY"
        ticker="THYAO"
        quantity={100}
        price={285.5}
        amount={28550}
        reason="RSI aşırı satım bölgesinde ve trend desteğinde."
        onConfirm={onConfirm}
      />
    );

    expect(screen.getByText(/Alım Emri Önerisi: THYAO/i)).toBeInTheDocument();
    expect(screen.getByText('BUY')).toBeInTheDocument();
    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('100')).toBeInTheDocument();
    expect(screen.getByText('285.5 ₺')).toBeInTheDocument();
    expect(screen.getByText('28550 ₺')).toBeInTheDocument();
    expect(screen.getByText(/RSI aşırı satım bölgesinde/i)).toBeInTheDocument();
  });

  it('renders SELL action card with details', () => {
    const onConfirm = vi.fn();
    render(
      <ProposedActionCard
        action="SELL"
        ticker="GARAN"
        quantity={50}
        price={112.4}
        amount={5620}
        reason="Hedef fiyata ulaşıldı, kâr realizasyonu."
        onConfirm={onConfirm}
      />
    );

    expect(screen.getByText(/Satım Emri Önerisi: GARAN/i)).toBeInTheDocument();
    expect(screen.getByText('SELL')).toBeInTheDocument();
  });

  it('renders HALT action card', () => {
    const onConfirm = vi.fn();
    render(
      <ProposedActionCard
        action="HALT"
        reason="Maksimum günlük drawdown eşiği aşıldı."
        onConfirm={onConfirm}
      />
    );

    expect(screen.getByText(/Acil Durdurma/i)).toBeInTheDocument();
    expect(screen.getByText('HALT')).toBeInTheDocument();
  });

  it('confirms action via SlideToConfirm single-click fallback seam', async () => {
    const onConfirm = vi.fn().mockResolvedValue(undefined);
    render(
      <ProposedActionCard
        action="BUY"
        ticker="THYAO"
        quantity={10}
        price={280}
        amount={2800}
        onConfirm={onConfirm}
      />
    );

    // SlideToConfirm includes a keyboard/click fallback button for accessibility: "(Tek tıkla onayla)"
    const confirmBtn = screen.getByRole('button', { name: /(Tek tıkla onayla)/i });
    expect(confirmBtn).toBeInTheDocument();

    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(onConfirm).toHaveBeenCalledTimes(1);
    });

    expect(screen.getByText(/İşlem Başarıyla Gerçekleştirildi ve İletildi/i)).toBeInTheDocument();
  });

  it('handles errors when onConfirm rejects', async () => {
    const onConfirm = vi.fn().mockRejectedValue(new Error('Yetersiz bakiye'));
    render(
      <ProposedActionCard action="BUY" ticker="THYAO" quantity={1000} onConfirm={onConfirm} />
    );

    const confirmBtn = screen.getByRole('button', { name: /(Tek tıkla onayla)/i });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(screen.getByText(/Yetersiz bakiye/i)).toBeInTheDocument();
    });
  });
});
