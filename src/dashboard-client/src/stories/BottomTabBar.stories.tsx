import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { MemoryRouter } from 'react-router-dom';
import { BottomTabBar } from '../components/ui/BottomTabBar';

const meta: Meta<typeof BottomTabBar> = {
  title: 'UI/BottomTabBar',
  component: BottomTabBar,
  tags: ['autodocs'],
  decorators: [
    (Story) => (
      <div className="border-border-card bg-bg-app relative min-h-[300px] w-full max-w-sm overflow-hidden rounded-3xl border p-4 shadow-2xl">
        <div className="text-text-muted mb-4 text-center font-mono text-xs">
          Mobil Görünüm Önizlemesi (375px)
        </div>
        <div className="text-text-secondary p-4 text-center text-sm">Sayfa İçeriği Alanı</div>
        <Story />
      </div>
    ),
  ],
};

export default meta;
type Story = StoryObj<typeof BottomTabBar>;

export const DashboardActive: Story = {
  decorators: [
    (Story) => (
      <MemoryRouter initialEntries={['/']}>
        <Story />
      </MemoryRouter>
    ),
  ],
  args: {
    onQuickTradeClick: () => alert('Hızlı Emir Formu Açıldı'),
  },
};

export const BacktestActive: Story = {
  decorators: [
    (Story) => (
      <MemoryRouter initialEntries={['/backtest']}>
        <Story />
      </MemoryRouter>
    ),
  ],
  args: {
    onQuickTradeClick: () => alert('Hızlı Emir Formu Açıldı'),
  },
};

export const StrategiesActive: Story = {
  decorators: [
    (Story) => (
      <MemoryRouter initialEntries={['/strategies']}>
        <Story />
      </MemoryRouter>
    ),
  ],
  args: {
    onQuickTradeClick: () => alert('Hızlı Emir Formu Açıldı'),
  },
};
