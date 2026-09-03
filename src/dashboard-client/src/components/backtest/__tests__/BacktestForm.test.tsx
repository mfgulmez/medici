import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BacktestForm } from '../BacktestForm';

vi.mock('../../../hooks/useDashboardData', () => ({
  useMarketOverview: () => ({
    data: { funds: [{ code: 'MAC' }, { code: 'TCD' }] },
    isLoading: false,
  }),
}));

vi.mock('../../../services/api', () => ({
  default: {
    get: vi.fn().mockResolvedValue([]),
    post: vi.fn().mockResolvedValue({}),
  },
}));

describe('BacktestForm Component', () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  it('renders standard backtest form fields and button', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm mode="backtest" onSubmit={vi.fn()} isLoading={false} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Run Backtest')).toBeInTheDocument();
    expect(screen.getByLabelText('Start Date')).toBeInTheDocument();
    expect(screen.getByLabelText('End Date')).toBeInTheDocument();
  });

  it('renders optimizer form submit button when mode is optimize', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm mode="optimize" onSubmit={vi.fn()} isLoading={false} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Run Optimizer')).toBeInTheDocument();
  });

  it('renders all 8 parameter range input fields in optimize mode', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm mode="optimize" onSubmit={vi.fn()} isLoading={false} />
      </QueryClientProvider>
    );

    expect(screen.getByLabelText(/Hızlı SMA Aralığı/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Yavaş SMA Aralığı/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/İşlem Sonrası Bekleme Günleri/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/RSI Alım Eşiği/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Dip Alım ATR Çarpanı/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Kâr Al ATR Çarpanı/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Kısmi Kâr Oranı/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/İzleyen Stop ATR Çarpanı/i)).toBeInTheDocument();
    expect(screen.getByText(/🎯 Genel Plato/i)).toBeInTheDocument();
    expect(screen.getByText(/🎯 BİST Hisse/i)).toBeInTheDocument();
    expect(screen.getByText(/🎯 TEFAS Değişken/i)).toBeInTheDocument();
    expect(screen.getByText(/🎯 Defansif Makro/i)).toBeInTheDocument();
    expect(screen.getByText(/🎯 Kıymetli Madenler/i)).toBeInTheDocument();
  });

  it('populates plateau preset values when preset button is clicked', async () => {
    const { fireEvent } = await import('@testing-library/react');
    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm mode="optimize" onSubmit={vi.fn()} isLoading={false} />
      </QueryClientProvider>
    );

    const presetBtn = screen.getByText(/🎯 Genel Plato/i);
    fireEvent.click(presetBtn);

    expect(screen.getByLabelText(/RSI Alım Eşiği/i)).toHaveValue('19,21,23');
    expect(screen.getByLabelText(/Dip Alım ATR Çarpanı/i)).toHaveValue('2.30,2.45,2.55');
    expect(screen.getByLabelText(/Kâr Al ATR Çarpanı/i)).toHaveValue('4.10,4.35,4.60');
    expect(screen.getByLabelText(/Hızlı SMA Aralığı/i)).toHaveValue('85,95,100');
    expect(screen.getByLabelText(/Yavaş SMA Aralığı/i)).toHaveValue('150,160,170');
    expect(screen.getByLabelText(/Kısmi Kâr Oranı/i)).toHaveValue('0.75,0.85,0.95');
    expect(screen.getByLabelText(/İşlem Sonrası Bekleme Günleri/i)).toHaveValue('2,3,4');
    expect(screen.getByLabelText(/İzleyen Stop ATR Çarpanı/i)).toHaveValue('2.10,2.35,2.50');
  });

  it('populates bist preset values when bist preset button is clicked', async () => {
    const { fireEvent } = await import('@testing-library/react');
    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm mode="optimize" onSubmit={vi.fn()} isLoading={false} />
      </QueryClientProvider>
    );

    const bistBtn = screen.getByText(/🎯 BİST Hisse/i);
    fireEvent.click(bistBtn);

    expect(screen.getByLabelText(/RSI Alım Eşiği/i)).toHaveValue('19,20,21');
    expect(screen.getByLabelText(/Dip Alım ATR Çarpanı/i)).toHaveValue('2.35,2.42,2.50');
    expect(screen.getByLabelText(/Kâr Al ATR Çarpanı/i)).toHaveValue('4.20,4.35,4.50');
    expect(screen.getByLabelText(/Hızlı SMA Aralığı/i)).toHaveValue('85,90,95');
    expect(screen.getByLabelText(/Yavaş SMA Aralığı/i)).toHaveValue('155,165,170');
    expect(screen.getByLabelText(/Kısmi Kâr Oranı/i)).toHaveValue('0.75,0.80,0.85');
    expect(screen.getByLabelText(/İşlem Sonrası Bekleme Günleri/i)).toHaveValue('2,3,4');
    expect(screen.getByLabelText(/İzleyen Stop ATR Çarpanı/i)).toHaveValue('2.15,2.25,2.35');
  });


  it('rounds high-precision floats to 2 decimals upon externalParams hydration', () => {
    const mockParams = {
      trailing_stop_atr_multiplier: 2.330106953236829,
      dip_buy_atr_multiplier: 2.458240159208852,
      profit_take_atr_multiplier: 4.365957145748756,
      profit_take_ratio: 0.782533909525678,
      risk_free_rate: 45.123456,
      source_optimization_id: 'opt_12345',
    };

    render(
      <QueryClientProvider client={queryClient}>
        <BacktestForm
          mode="backtest"
          onSubmit={vi.fn()}
          isLoading={false}
          externalParams={mockParams}
        />
      </QueryClientProvider>
    );

    const trailInput = screen.getByLabelText(/İzleyen Stop ATR Çarpanı/i);
    const dipInput = screen.getByLabelText(/Dip-Buy ATR Çarpanı/i);
    const ptInput = screen.getByLabelText(/Kar Al ATR Çarpanı/i);
    const ratioInput = screen.getByLabelText(/Kısmi Kar Alım Oranı/i);

    expect(trailInput).toHaveValue(2.33);
    expect(dipInput).toHaveValue(2.46);
    expect(ptInput).toHaveValue(4.37);
    expect(ratioInput).toHaveValue(0.78);
  });
});
