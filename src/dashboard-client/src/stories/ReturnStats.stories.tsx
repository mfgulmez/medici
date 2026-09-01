import type { Meta, StoryObj } from '@storybook/react';
import { ReturnStats } from '../components/ui/ReturnStats';

const meta: Meta<typeof ReturnStats> = {
  title: 'UI/ReturnStats',
  component: ReturnStats,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof ReturnStats>;

export const Default: Story = {
  args: {
    data: {
      mean: 0.0018,
      std: 0.0152,
      skewness: 0.45,
      kurtosis: 3.12,
      p5: -0.021,
      p95: 0.028,
    },
  },
};
