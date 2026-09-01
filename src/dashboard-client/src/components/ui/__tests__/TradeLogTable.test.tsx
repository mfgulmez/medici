import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect } from 'vitest';
import { TradeLogTable } from '../TradeLogTable';

describe('TradeLogTable Component', () => {
  const mockTrades = [
    {
      trade_date: '2026-01-15',
      settlement_date: '2026-01-17',
      asset_code: 'THYAO',
      action: 'BUY',
      reason: 'MOMENTUM_BREAKOUT',
      quantity: 1500,
      price: 320.5,
      execution_price: 320.5,
      commission: 15.0,
      stopaj: 0,
      pnl: null,
      pnl_pct: null,
    },
    {
      trade_date: '2026-02-10',
      settlement_date: '2026-02-12',
      asset_code: 'THYAO',
      action: 'SELL',
      reason: 'TRAILING_STOP',
      quantity: 1500,
      price: 360.0,
      execution_price: 360.0,
      commission: 18.0,
      stopaj: 592.5,
      pnl: 58500,
      pnl_pct: 12.32,
    },
  ];

  it('renders empty message when no trades provided', () => {
    render(<TradeLogTable trades={[]} />);
    expect(screen.getByText('İşlem geçmişi bulunamadı.')).toBeInTheDocument();
  });

  it('renders trade records with asset codes, action badges, and pnl', () => {
    render(<TradeLogTable trades={mockTrades} />);

    expect(screen.getAllByText('THYAO').length).toBeGreaterThan(0);
    expect(screen.getByText('ALIM')).toBeInTheDocument();
    expect(screen.getByText('SATIM')).toBeInTheDocument();
    expect(screen.getByText('İzsüren Stop')).toBeInTheDocument();
    expect(screen.getAllByText(/T\+2/).length).toBeGreaterThan(0);
    expect(screen.getByText(/58\.500/)).toBeInTheDocument();
  });
});
