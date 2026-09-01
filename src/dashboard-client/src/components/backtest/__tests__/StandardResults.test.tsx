import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { StandardResults } from '../results/StandardResults';

vi.mock('../../ui/TradingChart', () => ({
  TradingChart: () => <div data-testid="trading-chart">TradingChart</div>,
}));

vi.mock('../../ui/UnderwaterChart', () => ({
  UnderwaterChart: () => <div data-testid="underwater-chart">UnderwaterChart</div>,
}));

vi.mock('../../ui/Heatmap', () => ({
  Heatmap: () => <div data-testid="heatmap">Heatmap</div>,
}));

vi.mock('../../ui/ReturnStats', () => ({
  ReturnStats: () => <div data-testid="return-stats">ReturnStats</div>,
}));

vi.mock('../../ui/TradeLogTable', () => ({
  TradeLogTable: () => <div data-testid="trade-log-table">TradeLogTable</div>,
}));

describe('StandardResults Component', () => {
  const queryClient = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });

  const mockResult = {
    start_date: '2025-01-01',
    end_date: '2025-12-31',
    initial_capital: 100000,
    final_value: 145000,
    total_return: 45.0,
    cagr: 45.0,
    sharpe_ratio: 2.15,
    sortino_ratio: 3.42,
    calmar_ratio: 4.1,
    profit_factor: 1.85,
    win_rate: 0.65,
    max_drawdown: -10.5,
    total_trades: 28,
    daily_snapshots: [
      { date: '2025-01-01', total_value: 100000 },
      { date: '2025-12-31', total_value: 145000 },
    ],
    trade_log: [
      {
        trade_date: '2025-01-15',
        asset_code: 'MAC',
        action: 'BUY',
        quantity: 100,
        price: 50,
      },
    ],
  };

  it('renders nothing when activeResult is null', () => {
    const { container } = render(
      <QueryClientProvider client={queryClient}>
        <StandardResults activeResult={null} />
      </QueryClientProvider>
    );
    expect(container.firstChild).toBeNull();
  });

  it('renders key performance metrics and ratios', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <StandardResults activeResult={mockResult} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Sharpe')).toBeInTheDocument();
    expect(screen.getByText('2.15')).toBeInTheDocument();
    expect(screen.getByText('Sortino')).toBeInTheDocument();
    expect(screen.getByText('3.42')).toBeInTheDocument();
    expect(screen.getByText('Calmar')).toBeInTheDocument();
    expect(screen.getByText('4.10')).toBeInTheDocument();
    expect(screen.getByText('%65.0')).toBeInTheDocument();
    expect(screen.getByText('28')).toBeInTheDocument();
    expect(screen.getByTestId('trading-chart')).toBeInTheDocument();
    expect(screen.getByTestId('underwater-chart')).toBeInTheDocument();
  });
});
