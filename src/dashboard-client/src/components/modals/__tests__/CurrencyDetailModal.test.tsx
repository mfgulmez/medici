import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { CurrencyDetailModal } from '../CurrencyDetailModal';
import * as dashboardHooks from '../../../hooks/useDashboardData';

vi.mock('../../../hooks/useDashboardData', () => ({
  useMarketOverview: vi.fn(),
  useMarketHistorical: vi.fn(),
}));

// Mock PriceHistoryChart to keep focus on modal logic
vi.mock('../../dashboard/PriceHistoryChart', () => ({
  PriceHistoryChart: () => <div data-testid="price-history-chart">Chart</div>,
}));

describe('CurrencyDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();

    vi.mocked(dashboardHooks.useMarketOverview).mockReturnValue({
      data: {
        currencies: {
          'USD/TRY': 34.5,
          'EUR/TRY': 38.0,
        },
      },
      isLoading: false,
    } as any);

    vi.mocked(dashboardHooks.useMarketHistorical).mockReturnValue({
      data: {
        data: [
          { date: '2026-09-01', price: 34.2 },
          { date: '2026-09-02', price: 34.5 },
        ],
      },
      isLoading: false,
    } as any);
  });

  it('renders modal with USD currency info, live rate and converter', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal isOpen={true} onClose={() => {}} currencyCode="USD" />
      </QueryClientProvider>
    );

    expect(screen.getByText('Döviz / Kur Detayı')).toBeInTheDocument();
    expect(screen.getByText('Amerikan Doları')).toBeInTheDocument();
    expect(screen.getByText('USD/TRY')).toBeInTheDocument();
    expect(screen.getByTestId('price-history-chart')).toBeInTheDocument();
  });

  it('calculates currency conversion correctly for CURRENCY_TO_TRY', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal isOpen={true} onClose={() => {}} currencyCode="USD" />
      </QueryClientProvider>
    );

    const amountInput = document.getElementById('currency-amount-input') as HTMLInputElement;
    fireEvent.change(amountInput, { target: { value: '100' } });

    await waitFor(() => {
      // 100 * 34.5 = 3.450,00 TRY
      expect(screen.getByText(/3\.450,00 TRY/)).toBeInTheDocument();
    });
  });

  it('switches conversion direction to TRY_TO_CURRENCY', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal isOpen={true} onClose={() => {}} currencyCode="USD" />
      </QueryClientProvider>
    );

    const amountInput = document.getElementById('currency-amount-input') as HTMLInputElement;
    fireEvent.change(amountInput, { target: { value: '345' } });

    const switchBtn = screen.getByRole('button', { name: /Yönü Değiştir/i });
    fireEvent.click(switchBtn);

    await waitFor(() => {
      // 345 / 34.5 = 10.0000 $
      expect(screen.getByText(/10,0000 \$/)).toBeInTheDocument();
    });
  });

  it('triggers onTrade callback when trade button is clicked', () => {
    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal isOpen={true} onClose={onClose} currencyCode="USD" onTrade={onTrade} />
      </QueryClientProvider>
    );

    const tradeBtn = screen.getByRole('button', { name: /Hızlı Alım \/ Satım Yap/i });
    fireEvent.click(tradeBtn);

    expect(onTrade).toHaveBeenCalledWith('USD', 'BUY', 34.5);
    expect(onClose).toHaveBeenCalled();
  });

  it('handles currencyCode as object and unknown currency fallback', () => {
    const { rerender } = render(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal
          isOpen={true}
          onClose={() => {}}
          currencyCode={{ code: 'EUR' } as any}
        />
      </QueryClientProvider>
    );
    expect(screen.getByText('Euro')).toBeInTheDocument();

    rerender(
      <QueryClientProvider client={queryClient}>
        <CurrencyDetailModal isOpen={true} onClose={() => {}} currencyCode="XYZ" />
      </QueryClientProvider>
    );
    expect(screen.getByText('XYZ Döviz Kuru')).toBeInTheDocument();
  });
});
