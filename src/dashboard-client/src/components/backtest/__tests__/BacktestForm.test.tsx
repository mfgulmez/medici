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
});
