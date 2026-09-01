import type { Meta, StoryObj } from '@storybook/react';
import { Heatmap } from '../components/ui/Heatmap';

const meta: Meta<typeof Heatmap> = {
  title: 'UI/Heatmap',
  component: Heatmap,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof Heatmap>;

export const Default: Story = {
  args: {
    data: {
      2025: {
        1: 4.2,
        2: -1.5,
        3: 6.8,
        4: 2.1,
        5: 5.4,
        6: -0.8,
        7: 3.2,
        8: 8.4,
        9: -2.3,
        10: 4.1,
        11: 1.9,
        12: 3.5,
        13: 39.2,
      },
      2026: {
        1: 5.1,
        2: 3.4,
        3: 7.2,
        4: null,
        5: null,
        6: null,
        7: null,
        8: null,
        9: null,
        10: null,
        11: null,
        12: null,
        13: 16.4,
      },
    },
  },
};
