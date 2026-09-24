import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { PriceHistoryChart, type PriceHistoryItem } from '../PriceHistoryChart';
import type { TimeframeConfig } from '../../../hooks/usePriceHistoryStats';

let capturedLineProps: any = null;

vi.mock('react-chartjs-2', () => ({
  Line: (props: any) => {
    capturedLineProps = props;
    return (
      <div data-testid="mock-line-chart">
        <span data-testid="chart-label">{props.data?.datasets?.[0]?.label}</span>
      </div>
    );
  },
}));

vi.mock('../../../hooks/useChartTheme', () => ({
  useChartTheme: () => ({
    primary: '#10B981',
    textColor: '#94A3B8',
    gridColor: 'rgba(255,255,255,0.05)',
    gridColorSubtle: 'rgba(255,255,255,0.02)',
  }),
}));

describe('PriceHistoryChart Component', () => {
  const defaultSelectedTf: TimeframeConfig = {
    id: '1M',
    label: '1A',
    days: 30,
    title: '1 Aylık',
  };

  beforeEach(() => {
    capturedLineProps = null;
    vi.clearAllMocks();
  });

  it('renders title and timeframe selector buttons with correct active state', () => {
    const setTimeframe = vi.fn();

    render(
      <PriceHistoryChart
        timeframe="1M"
        setTimeframe={setTimeframe}
        selectedTf={defaultSelectedTf}
        normalizedHistory={[]}
      />
    );

    // Header title
    expect(screen.getByText('1 Aylık Fiyat Trendi')).toBeInTheDocument();

    // Timeframe group
    const group = screen.getByRole('group', { name: /Zaman Aralığı Seçici/i });
    expect(group).toBeInTheDocument();

    // Buttons
    const buttons = ['1H', '1A', '3A', '1Y', 'TÜM'];
    buttons.forEach((label) => {
      expect(screen.getByRole('button', { name: label })).toBeInTheDocument();
    });

    // 1A (1M) is active
    const activeBtn = screen.getByRole('button', { name: '1A' });
    expect(activeBtn.className).toContain('bg-primary');

    // Click another timeframe (3A -> 3M)
    const btn3M = screen.getByRole('button', { name: '3A' });
    fireEvent.click(btn3M);
    expect(setTimeframe).toHaveBeenCalledWith('3M');
  });

  it('renders loading skeleton when isHistoryLoading is true', () => {
    const { container } = render(
      <PriceHistoryChart
        timeframe="1M"
        setTimeframe={vi.fn()}
        selectedTf={defaultSelectedTf}
        isHistoryLoading={true}
        normalizedHistory={[]}
      />
    );

    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
    expect(screen.queryByTestId('mock-line-chart')).not.toBeInTheDocument();
  });

  it('renders empty message when normalizedHistory is empty and no fallbackNode is given', () => {
    render(
      <PriceHistoryChart
        timeframe="1M"
        setTimeframe={vi.fn()}
        selectedTf={defaultSelectedTf}
        isHistoryLoading={false}
        normalizedHistory={[]}
      />
    );

    expect(screen.getByText('Geçmiş veri bulunamadı.')).toBeInTheDocument();
  });

  it('renders fallbackNode when normalizedHistory is empty and fallbackNode is provided', () => {
    render(
      <PriceHistoryChart
        timeframe="1M"
        setTimeframe={vi.fn()}
        selectedTf={defaultSelectedTf}
        isHistoryLoading={false}
        normalizedHistory={[]}
        fallbackNode={<div data-testid="custom-fallback">Grafik yüklenemedi</div>}
      />
    );

    expect(screen.getByTestId('custom-fallback')).toBeInTheDocument();
    expect(screen.queryByText('Geçmiş veri bulunamadı.')).not.toBeInTheDocument();
  });

  it('renders Line chart with correct datasets, colors, and options when history is provided', () => {
    const mockHistory: PriceHistoryItem[] = [
      { date: '2026-09-01T10:00:00Z', price: '250.50' },
      { date: '2026-09-02T10:00:00Z', price: 260.0 },
    ];

    render(
      <PriceHistoryChart
        timeframe="1M"
        setTimeframe={vi.fn()}
        selectedTf={defaultSelectedTf}
        isHistoryLoading={false}
        normalizedHistory={mockHistory}
        dataLabel="Hisse Fiyatı"
        colorVar="--color-success"
      />
    );

    expect(screen.getByTestId('mock-line-chart')).toBeInTheDocument();
    expect(capturedLineProps).not.toBeNull();

    const dataset = capturedLineProps.data.datasets[0];
    expect(dataset.label).toBe('Hisse Fiyatı');
    expect(dataset.data).toEqual([250.5, 260.0]);
    expect(dataset.borderColor).toBe('#10B981'); // from useChartTheme primary
    expect(dataset.backgroundColor).toContain('--color-success');
    expect(dataset.fill).toBe(true);

    // Test chart tooltip callbacks
    const tooltipCallbacks = capturedLineProps.options.plugins.tooltip.callbacks;
    expect(tooltipCallbacks.title([])).toBe('');
    expect(tooltipCallbacks.title([{ dataIndex: 0 }])).toBeDefined();
    expect(tooltipCallbacks.label({ raw: '250.50' })).toBe('Hisse Fiyatı: ₺250.50');

    // Test scale tick callback
    const yTickCallback = capturedLineProps.options.scales.y.ticks.callback;
    expect(yTickCallback(250)).toBe('₺250');
  });

  it('uses fallbackColor when provided for the dataset border color', () => {
    const mockHistory: PriceHistoryItem[] = [{ date: '2026-09-01T10:00:00Z', price: 100 }];

    render(
      <PriceHistoryChart
        timeframe="1W"
        setTimeframe={vi.fn()}
        selectedTf={{ id: '1W', label: '1H', days: 7, title: '1 Haftalık' }}
        isHistoryLoading={false}
        normalizedHistory={mockHistory}
        fallbackColor="#EF4444"
      />
    );

    const dataset = capturedLineProps.data.datasets[0];
    expect(dataset.borderColor).toBe('#EF4444');
  });
});
