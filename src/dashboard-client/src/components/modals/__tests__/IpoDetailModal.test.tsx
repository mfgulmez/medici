import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { IpoDetailModal } from '../IpoDetailModal';
import * as dashboardHooks from '../../../hooks/useDashboardData';

vi.mock('../../../hooks/useDashboardData', () => ({
  useMarketHistorical: vi.fn(),
}));

vi.mock('../../dashboard/PriceHistoryChart', () => ({
  PriceHistoryChart: () => <div data-testid="ipo-price-chart">IPO Chart</div>,
}));

describe('IpoDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();

    vi.mocked(dashboardHooks.useMarketHistorical).mockReturnValue({
      data: { data: [{ date: '2026-09-01', price: 40 }] },
      isLoading: false,
    } as any);
  });

  it('renders nothing when ipoData is null', () => {
    const { container } = render(
      <QueryClientProvider client={queryClient}>
        <IpoDetailModal isOpen={true} onClose={() => {}} ipoData={null} />
      </QueryClientProvider>
    );

    expect(container.firstChild).toBeNull();
  });

  it('renders active book building state with Halka Arza Katıl button', () => {
    const onTrade = vi.fn();
    const onClose = vi.fn();

    const activeIpo = {
      asset_code: 'TABGD',
      company_name: 'TAB Gıda Sanayi',
      status: 'ACTIVE',
      price: 130.0,
      book_building_dates: '18-20 Ekim',
    };

    render(
      <QueryClientProvider client={queryClient}>
        <IpoDetailModal isOpen={true} onClose={onClose} ipoData={activeIpo} onTrade={onTrade} />
      </QueryClientProvider>
    );

    expect(screen.getByRole('heading', { name: 'TABGD' })).toBeInTheDocument();
    expect(screen.getByText('TAB Gıda Sanayi')).toBeInTheDocument();
    expect(screen.getByText('18-20 Ekim')).toBeInTheDocument();

    const joinBtn = screen.getByRole('button', { name: 'Halka Arza Katıl' });
    expect(joinBtn).toBeInTheDocument();

    fireEvent.click(joinBtn);
    expect(onTrade).toHaveBeenCalledWith('TABGD', 'BUY', 130.0);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders listed IPO with secondary market trading button and chart', () => {
    const onTrade = vi.fn();
    const onClose = vi.fn();

    const listedIpo = {
      asset_code: 'KOTON',
      company_name: 'Koton Mağazacılık',
      status: 'LISTED',
      price: 30.5,
      bist_price: 38.2,
    };

    render(
      <QueryClientProvider client={queryClient}>
        <IpoDetailModal isOpen={true} onClose={onClose} ipoData={listedIpo} onTrade={onTrade} />
      </QueryClientProvider>
    );

    expect(screen.getByRole('heading', { name: 'KOTON' })).toBeInTheDocument();
    expect(screen.getByText('Koton Mağazacılık')).toBeInTheDocument();
    expect(screen.getByTestId('ipo-price-chart')).toBeInTheDocument();

    const tradeBtn = screen.getByRole('button', { name: 'Hızlı Alım / Satım Yap' });
    expect(tradeBtn).toBeInTheDocument();

    fireEvent.click(tradeBtn);
    expect(onTrade).toHaveBeenCalledWith('KOTON', 'BUY', 30.5);
    expect(onClose).toHaveBeenCalled();
  });

  it('renders upcoming IPO notification note without trade CTA', () => {
    const upcomingIpo = {
      asset_code: 'RODRG',
      company_name: 'Rodrigo Tekstil',
      status: 'UPCOMING',
      price: null,
    };

    render(
      <QueryClientProvider client={queryClient}>
        <IpoDetailModal isOpen={true} onClose={() => {}} ipoData={upcomingIpo} />
      </QueryClientProvider>
    );

    expect(screen.getByRole('heading', { name: 'RODRG' })).toBeInTheDocument();
    expect(
      screen.getByText('Talep toplama başladığında bilgilendirileceksiniz.')
    ).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: 'Halka Arza Katıl' })).not.toBeInTheDocument();
  });
});
