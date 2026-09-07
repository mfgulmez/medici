import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { TradingChart } from '../components/ui/TradingChart';

const meta: Meta<typeof TradingChart> = {
  title: 'UI/TradingChart',
  component: TradingChart,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof TradingChart>;

const mockTimeSeries = [
  { time: '2026-08-01', value: 100000 },
  { time: '2026-08-02', value: 101500 },
  { time: '2026-08-03', value: 101200 },
  { time: '2026-08-04', value: 103400 },
  { time: '2026-08-05', value: 102800 },
  { time: '2026-08-08', value: 104500 },
  { time: '2026-08-09', value: 106000 },
  { time: '2026-08-10', value: 105200 },
  { time: '2026-08-11', value: 107800 },
  { time: '2026-08-12', value: 109500 },
  { time: '2026-08-15', value: 108900 },
  { time: '2026-08-16', value: 111200 },
  { time: '2026-08-17', value: 112500 },
  { time: '2026-08-18', value: 114000 },
  { time: '2026-08-19', value: 113600 },
  { time: '2026-08-22', value: 116200 },
];

const mockTrades = [
  { date: '2026-08-04', action: 'BUY', symbol: 'THYAO', price: 103400 },
  { date: '2026-08-12', action: 'SELL', symbol: 'GARAN', price: 109500 },
  { date: '2026-08-17', action: 'BUY', symbol: 'ASELS', price: 112500 },
];

export const PortfolioEquityCurve: Story = {
  args: {
    data: mockTimeSeries,
    trades: mockTrades,
    height: 350,
  },
  decorators: [
    (Story) => (
      <div className="border-border-card bg-surface-card w-full max-w-3xl rounded-xl border p-4">
        <h4 className="font-heading text-text-main mb-3 text-sm font-bold">
          Portföy Değer Eğrisi & İşlem Noktaları
        </h4>
        <Story />
      </div>
    ),
  ],
};

export const WithoutTrades: Story = {
  args: {
    data: mockTimeSeries,
    trades: [],
    height: 300,
  },
  decorators: [
    (Story) => (
      <div className="border-border-card bg-surface-card w-full max-w-3xl rounded-xl border p-4">
        <Story />
      </div>
    ),
  ],
};

export const EmptyChart: Story = {
  args: {
    data: [],
    trades: [],
    height: 300,
  },
  decorators: [
    (Story) => (
      <div className="border-border-card bg-surface-card w-full max-w-3xl rounded-xl border p-4">
        <Story />
      </div>
    ),
  ],
};
