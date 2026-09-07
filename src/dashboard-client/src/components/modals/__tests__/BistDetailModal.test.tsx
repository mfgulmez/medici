import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BistDetailModal } from '../BistDetailModal';
import * as dashboardHooks from '../../../hooks/useDashboardData';

vi.mock('../../../hooks/useDashboardData', () => ({
  useBistDetail: vi.fn(),
  useMarketHistorical: vi.fn(),
}));

vi.mock('../../dashboard/PriceHistoryChart', () => ({
  PriceHistoryChart: () => <div data-testid="bist-price-chart">Price Chart</div>,
}));

describe('BistDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();

    vi.mocked(dashboardHooks.useMarketHistorical).mockReturnValue({
      data: { data: [{ date: '2026-09-01', price: 290 }] },
      isLoading: false,
    } as any);
  });

  it('renders loading skeleton when fetching stock details', () => {
    vi.mocked(dashboardHooks.useBistDetail).mockReturnValue({
      data: null,
      isLoading: true,
      isError: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <BistDetailModal isOpen={true} onClose={() => {}} stockCode="THYAO" onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Hisse Detayı')).toBeInTheDocument();
    expect(screen.getByRole('dialog')).toBeInTheDocument();
  });

  it('renders error state and triggers retry', () => {
    const refetch = vi.fn();
    vi.mocked(dashboardHooks.useBistDetail).mockReturnValue({
      data: null,
      isLoading: false,
      isError: true,
      error: new Error('Ağ hatası'),
      refetch,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <BistDetailModal isOpen={true} onClose={() => {}} stockCode="THYAO" onTrade={() => {}} />
      </QueryClientProvider>
    );

    const retryBtn = screen.getByRole('button', { name: /Yeniden Dene/i });
    expect(retryBtn).toBeInTheDocument();

    fireEvent.click(retryBtn);
    expect(refetch).toHaveBeenCalled();
  });

  it('renders full equity details, disclaimer, and executes buy trade', () => {
    vi.mocked(dashboardHooks.useBistDetail).mockReturnValue({
      data: {
        symbol: 'THYAO',
        price: 312.75,
        details: { name: 'Türk Hava Yolları A.O.' },
      },
      isLoading: false,
      isError: false,
    } as any);

    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <BistDetailModal isOpen={true} onClose={onClose} stockCode="THYAO" onTrade={onTrade} />
      </QueryClientProvider>
    );

    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('Türk Hava Yolları A.O.')).toBeInTheDocument();
    expect(screen.getByText(/15 dakika gecikmeli/i)).toBeInTheDocument();
    expect(screen.getByTestId('bist-price-chart')).toBeInTheDocument();

    const buyBtn = screen.getByRole('button', { name: 'Alış Emri' });
    fireEvent.click(buyBtn);

    expect(onTrade).toHaveBeenCalledWith('THYAO', 'BUY', 312.75);
    expect(onClose).toHaveBeenCalled();
  });

  it('executes sell trade when Satış Emri is clicked', () => {
    vi.mocked(dashboardHooks.useBistDetail).mockReturnValue({
      data: {
        symbol: 'ASELS',
        price: 64.2,
        details: { name: 'Aselsan Elektronik' },
      },
      isLoading: false,
      isError: false,
    } as any);

    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <BistDetailModal isOpen={true} onClose={onClose} stockCode="ASELS" onTrade={onTrade} />
      </QueryClientProvider>
    );

    const sellBtn = screen.getByRole('button', { name: 'Satış Emri' });
    fireEvent.click(sellBtn);

    expect(onTrade).toHaveBeenCalledWith('ASELS', 'SELL', 64.2);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders empty state when no data is returned', () => {
    vi.mocked(dashboardHooks.useBistDetail).mockReturnValue({
      data: null,
      isLoading: false,
      isError: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <BistDetailModal isOpen={true} onClose={() => {}} stockCode="ASELS" onTrade={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Hisse Bulunamadı')).toBeInTheDocument();
  });
});
