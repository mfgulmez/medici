import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { TradingChart } from '../TradingChart';

vi.mock('lightweight-charts', () => {
  return {
    createChart: vi.fn(() => ({
      addSeries: vi.fn(() => ({
        setData: vi.fn(),
      })),
      timeScale: vi.fn(() => ({
        fitContent: vi.fn(),
      })),
      applyOptions: vi.fn(),
      remove: vi.fn(),
    })),
    AreaSeries: {},
    createSeriesMarkers: vi.fn(() => ({
      setMarkers: vi.fn(),
    })),
  };
});

describe('TradingChart Component', () => {
  const mockData = [
    { date: '2026-01-01', total_value: '100000' },
    { date: '2026-01-02', total_value: '105000' },
  ];

  it('renders chart container with accessible role and aria-label', () => {
    render(<TradingChart data={mockData} height={350} />);
    expect(
      screen.getByRole('img', { name: /(portfolio equity curve|Portföy Özkaynak Eğrisi Grafiği)/i })
    ).toBeInTheDocument();
  });
});
