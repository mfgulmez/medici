import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { TradeLogTable, TradeLogItem } from '../components/ui/TradeLogTable';

const meta: Meta<typeof TradeLogTable> = {
  title: 'UI/TradeLogTable',
  component: TradeLogTable,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof TradeLogTable>;

const mockTrades: TradeLogItem[] = [
  {
    trade_date: '2026-09-01T10:30:00Z',
    settlement_date: '2026-09-03',
    asset_code: 'THYAO',
    action: 'BUY',
    reason: 'RSI Aşırı Satım Kırılımı',
    quantity: 250,
    price: 305.5,
    execution_price: 305.5,
    commission: 15.28,
    stopaj: 0,
    pnl: null,
    pnl_pct: null,
  },
  {
    trade_date: '2026-08-28T14:15:00Z',
    settlement_date: '2026-08-30',
    asset_code: 'GARAN',
    action: 'SELL',
    reason: 'Hedef Fiyat Kâr Realizasyonu',
    quantity: 1000,
    price: 118.4,
    execution_price: 118.4,
    commission: 23.68,
    stopaj: 0,
    pnl: 14200,
    pnl_pct: 12.05,
  },
  {
    trade_date: '2026-08-25T11:00:00Z',
    settlement_date: '2026-08-27',
    asset_code: 'ASELS',
    action: 'SELL',
    reason: 'Monotonic Ratchet Trailing Stop',
    quantity: 400,
    price: 62.1,
    execution_price: 62.05,
    commission: 4.96,
    stopaj: 0,
    pnl: -1250,
    pnl_pct: -4.8,
  },
  {
    trade_date: '2026-08-20T09:45:00Z',
    settlement_date: '2026-08-22',
    asset_code: 'TI2',
    action: 'BUY',
    reason: 'Nakit Getiri Parkı (TEFAS)',
    quantity: 50000,
    price: 1.845,
    execution_price: 1.845,
    commission: 0,
    stopaj: 0,
    pnl: null,
    pnl_pct: null,
  },
];

export const Populated: Story = {
  args: {
    trades: mockTrades,
    isLoading: false,
  },
  decorators: [
    (Story) => (
      <div className="w-full max-w-4xl p-4">
        <Story />
      </div>
    ),
  ],
};

export const Loading: Story = {
  args: {
    isLoading: true,
  },
  decorators: [
    (Story) => (
      <div className="w-full max-w-4xl p-4">
        <Story />
      </div>
    ),
  ],
};

export const Empty: Story = {
  args: {
    trades: [],
    isLoading: false,
  },
  decorators: [
    (Story) => (
      <div className="w-full max-w-4xl p-4">
        <Story />
      </div>
    ),
  ],
};
