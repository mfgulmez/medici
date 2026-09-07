import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { UnderwaterChart } from '../components/ui/UnderwaterChart';

const meta: Meta<typeof UnderwaterChart> = {
  title: 'UI/UnderwaterChart',
  component: UnderwaterChart,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof UnderwaterChart>;

const mockDrawdownSeries = [
  { time: '2026-08-01', total_value: 100000 },
  { time: '2026-08-02', total_value: 102000 }, // peak: 102k (0% dd)
  { time: '2026-08-03', total_value: 99960 }, // -2.0% dd
  { time: '2026-08-04', total_value: 97920 }, // -4.0% dd
  { time: '2026-08-05', total_value: 94860 }, // -7.0% dd
  { time: '2026-08-08', total_value: 91800 }, // -10.0% max dd
  { time: '2026-08-09', total_value: 93840 }, // -8.0% dd
  { time: '2026-08-10', total_value: 96900 }, // -5.0% dd
  { time: '2026-08-11', total_value: 100980 }, // -1.0% dd
  { time: '2026-08-12', total_value: 103000 }, // new peak: 103k (0% dd)
  { time: '2026-08-15', total_value: 100940 }, // -2.0% dd
  { time: '2026-08-16', total_value: 104500 }, // new peak: 104.5k (0% dd)
];

export const HistoricalDrawdownCurve: Story = {
  args: {
    data: mockDrawdownSeries,
    height: 250,
  },
  decorators: [
    (Story) => (
      <div className="border-border-card bg-surface-card w-full max-w-2xl rounded-xl border p-4">
        <div className="mb-3 flex items-center justify-between">
          <h4 className="font-heading text-text-main text-sm font-bold">
            Sualtı (Underwater) Eğrisi — Max DD: -10.00%
          </h4>
          <span className="text-2xs text-danger font-mono font-bold">Risk Metriği</span>
        </div>
        <Story />
      </div>
    ),
  ],
};

export const EmptyDrawdown: Story = {
  args: {
    data: [],
    height: 200,
  },
  decorators: [
    (Story) => (
      <div className="border-border-card bg-surface-card w-full max-w-2xl rounded-xl border p-4">
        <Story />
      </div>
    ),
  ],
};
