import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { FundDetailModal } from '../FundDetailModal';
import * as dashboardHooks from '../../../hooks/useDashboardData';

vi.mock('../../../hooks/useDashboardData', () => ({
  useFundDetail: vi.fn(),
  useMarketHistorical: vi.fn(),
}));

vi.mock('../../dashboard/PriceHistoryChart', () => ({
  PriceHistoryChart: () => <div data-testid="fund-chart">Fund Chart</div>,
}));

describe('FundDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();

    vi.mocked(dashboardHooks.useMarketHistorical).mockReturnValue({
      data: { data: [{ date: '2026-09-01', price: 1.25 }] },
      isLoading: false,
    } as any);
  });

  it('renders loading skeleton when fetching fund details', () => {
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: null,
      isLoading: true,
      isError: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={() => {}} fundCode="TI2" onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Fon Detayı')).toBeInTheDocument();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('renders TEFAS forward NAV disclaimer and valor days', () => {
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: {
        fund_code: 'TI2',
        title: 'İş Portföy Para Piyasası Fonu',
        price: 1.8745,
        buy_valor_days: 0,
        sell_valor_days: 1,
      },
      isLoading: false,
      isError: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={() => {}} fundCode="TI2" onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('TI2')).toBeInTheDocument();
    expect(screen.getByText('İş Portföy Para Piyasası Fonu')).toBeInTheDocument();
    expect(screen.getByText('TEFAS')).toBeInTheDocument();

    // Valor days
    expect(screen.getByText('Alış Valörü')).toBeInTheDocument();
    expect(screen.getByText('T+0')).toBeInTheDocument();
    expect(screen.getByText('Satış Valörü')).toBeInTheDocument();
    expect(screen.getByText('T+1')).toBeInTheDocument();

    // Forward pricing warning
    expect(
      screen.getByText('TEFAS ileri fiyatlama prensipleri gereğince valörlü işlem görür.')
    ).toBeInTheDocument();
  });

  it('dispatches onTrade when Fon Alış Emri is clicked', () => {
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: {
        fund_code: 'MAC',
        title: 'Marmara Capital Hisse Fonu',
        price: 3.456,
        buy_valor_days: 1,
        sell_valor_days: 2,
      },
      isLoading: false,
      isError: false,
    } as any);

    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={onClose} fundCode="MAC" onTrade={onTrade} />
      </QueryClientProvider>
    );

    const buyBtn = screen.getByRole('button', { name: 'Fon Alış Emri' });
    fireEvent.click(buyBtn);

    expect(onTrade).toHaveBeenCalledWith('MAC', 'BUY', 3.456);
    expect(onClose).toHaveBeenCalled();
  });

  it('dispatches onTrade when Fon Satış Emri is clicked', () => {
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: {
        fund_code: 'MAC',
        title: 'Marmara Capital Hisse Fonu',
        price: 3.456,
      },
      isLoading: false,
      isError: false,
    } as any);

    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={onClose} fundCode="MAC" onTrade={onTrade} />
      </QueryClientProvider>
    );

    const sellBtn = screen.getByRole('button', { name: 'Fon Satış Emri' });
    fireEvent.click(sellBtn);

    expect(onTrade).toHaveBeenCalledWith('MAC', 'SELL', 3.456);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders error state and handles retry', () => {
    const refetch = vi.fn();
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: null,
      isLoading: false,
      isError: true,
      error: new Error('Failed to load'),
      refetch,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={() => {}} fundCode="TI2" onTrade={() => {}} />
      </QueryClientProvider>
    );

    const retryBtn = screen.getByRole('button', { name: /Yeniden Dene/i });
    fireEvent.click(retryBtn);
    expect(refetch).toHaveBeenCalled();
  });

  it('renders empty state when no data returned', () => {
    vi.mocked(dashboardHooks.useFundDetail).mockReturnValue({
      data: null,
      isLoading: false,
      isError: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <FundDetailModal isOpen={true} onClose={() => {}} fundCode="TI2" onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Fon Bulunamadı')).toBeInTheDocument();
  });
});
