import React from 'react';
import { render, screen } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { UnderwaterChart } from '../UnderwaterChart';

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
  };
});

describe('UnderwaterChart Component', () => {
  const mockData = [
    { date: '2026-01-01', total_value: '100000' },
    { date: '2026-01-02', total_value: '95000' },
    { date: '2026-01-03', total_value: '98000' },
  ];

  it('renders underwater drawdown chart with accessible role and aria-label', () => {
    render(<UnderwaterChart data={mockData} height={250} />);
    expect(
      screen.getByRole('img', { name: /(underwater drawdown|Sualtı Kayıp Oranı Grafiği)/i })
    ).toBeInTheDocument();
  });
});
