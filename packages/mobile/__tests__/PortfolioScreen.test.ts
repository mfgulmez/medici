import React from 'react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import ReactTestRenderer, { act } from 'react-test-renderer';
import { PortfolioScreen } from '../src/screens/PortfolioScreen';
import * as shared from '@medici/shared';

vi.mock('@medici/shared', async () => {
  const actual = await vi.importActual<any>('@medici/shared');
  return {
    ...actual,
    usePortfolio: vi.fn(),
    usePerformance: vi.fn(),
  };
});

describe('PortfolioScreen', () => {
  const mockRefetchPortfolio = vi.fn();
  const mockRefetchPerformance = vi.fn();

  const mockPortfolioData = {
    total_value: '1250000.50',
    total_cost: '1000000.00',
    total_return: '250000.50',
    total_return_pct: 25.0,
    cash_balance: '150000.00',
    pending_cash: '0',
    allocation: {
      BIST: 0.65,
      TEFAS: 0.25,
      DÖVİZ: 0.1,
    },
    holdings: [
      {
        asset_code: 'THYAO',
        asset_type: 'BIST',
        quantity: 500,
        cost_basis: 250.0,
        current_price: 310.5,
        current_value: 155250.0,
        pnl: 30250.0,
        pnl_pct: 24.2,
        sell_valor_days: 2,
        stopaj_rate: 0.0,
      },
      {
        asset_code: 'TI2',
        asset_type: 'TEFAS',
        quantity: 10000,
        cost_basis: 1.5,
        current_price: 1.85,
        current_value: 18500.0,
        pnl: 3500.0,
        pnl_pct: 23.33,
        sell_valor_days: 1,
        stopaj_rate: 0.1,
      },
    ],
  };

  beforeEach(() => {
    vi.clearAllMocks();
    (shared.usePerformance as any).mockReturnValue({
      data: [{ date: '2026-09-01', value: 1200000 }],
      isLoading: false,
      refetch: mockRefetchPerformance,
    });
  });

  it('renders Loading state when data is being fetched', () => {
    (shared.usePortfolio as any).mockReturnValue({
      data: null,
      isLoading: true,
      isError: false,
      refetch: mockRefetchPortfolio,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(PortfolioScreen));
    });

    expect(tree.root.findByProps({ testID: 'portfolio-loading' })).toBeTruthy();
    expect(JSON.stringify(tree.toJSON())).toContain('Portföy Verileri Yükleniyor');
  });

  it('renders Error state with retry CTA on fetch failure', () => {
    (shared.usePortfolio as any).mockReturnValue({
      data: null,
      isLoading: false,
      isError: true,
      error: new Error('Ağ bağlantı hatası'),
      refetch: mockRefetchPortfolio,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(PortfolioScreen));
    });

    expect(tree.root.findByProps({ testID: 'portfolio-error' })).toBeTruthy();
    expect(JSON.stringify(tree.toJSON())).toContain('Portföy Yüklenemedi');

    const retryBtn = tree.root.findByProps({ accessibilityLabel: 'Yeniden Dene' });
    act(() => {
      retryBtn.props.onPress();
    });
    expect(mockRefetchPortfolio).toHaveBeenCalledTimes(1);
  });

  it('renders portfolio KPIs and FlashList progressive disclosure holdings cards', () => {
    (shared.usePortfolio as any).mockReturnValue({
      data: mockPortfolioData,
      isLoading: false,
      isError: false,
      refetch: mockRefetchPortfolio,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(PortfolioScreen));
    });

    expect(tree.root.findByProps({ testID: 'portfolio-screen' })).toBeTruthy();

    // Verify KPI overview values
    const kpiVal = tree.root.findByProps({ testID: 'kpi-total-value' });
    expect(JSON.stringify(kpiVal.props.children)).toContain('1.250.000,50');

    const kpiReturn = tree.root.findByProps({ testID: 'kpi-total-return' });
    expect(JSON.stringify(kpiReturn.props.children)).toContain('250.000,50');

    // Verify Holdings cards render
    const thyaoCard = tree.root.findByProps({ testID: 'holding-card-THYAO' });
    const ti2Card = tree.root.findByProps({ testID: 'holding-card-TI2' });
    expect(thyaoCard).toBeTruthy();
    expect(ti2Card).toBeTruthy();

    // Before tapping toggle: detail tray is collapsed
    expect(thyaoCard.findAllByProps({ testID: 'holding-card-THYAO-tray' }).length).toBe(0);

    // Tap to expand progressive disclosure tray
    const toggleBtn = tree.root.findByProps({ testID: 'holding-card-THYAO-toggle' });
    act(() => {
      toggleBtn.props.onPress();
    });

    // After expansion: detail tray reveals Cost Basis, Valör, Stopaj, and Action buttons
    const tray = tree.root.findByProps({ testID: 'holding-card-THYAO-tray' });
    expect(tray).toBeTruthy();
    const texts = tray.findAllByType('Text' as any).map((t: any) =>
      Array.isArray(t.props.children) ? t.props.children.join('') : String(t.props.children)
    );
    expect(texts).toContain('Maliyet');
    expect(texts).toContain('Valör Süresi');
    expect(texts).toContain('T+2');

    // Quick trade action buttons exist
    const buyBtn = tree.root.findByProps({ testID: 'holding-card-THYAO-buy-btn' });
    const sellBtn = tree.root.findByProps({ testID: 'holding-card-THYAO-sell-btn' });
    expect(buyBtn).toBeTruthy();
    expect(sellBtn).toBeTruthy();

    // Tapping Buy opens QuickTradeModal
    act(() => {
      buyBtn.props.onPress();
    });
    expect(tree.root.findByProps({ testID: 'quick-trade-modal' })).toBeTruthy();
  });

  it('renders Empty state when user has no holdings', () => {
    (shared.usePortfolio as any).mockReturnValue({
      data: {
        ...mockPortfolioData,
        holdings: [],
      },
      isLoading: false,
      isError: false,
      refetch: mockRefetchPortfolio,
    });

    let tree: any;
    act(() => {
      tree = ReactTestRenderer.create(React.createElement(PortfolioScreen));
    });

    expect(tree.root.findByProps({ testID: 'portfolio-empty' })).toBeTruthy();
    expect(JSON.stringify(tree.toJSON())).toContain('Henüz Pozisyon Yok');
  });
});
