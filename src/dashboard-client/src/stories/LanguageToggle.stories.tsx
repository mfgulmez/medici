import type { Meta, StoryObj } from '@storybook/react';
import { LanguageToggle } from '../components/ui/LanguageToggle';

const meta = {
  title: 'UI Primitives/LanguageToggle',
  component: LanguageToggle,
  parameters: {
    layout: 'centered',
  },
  tags: ['autodocs'],
} satisfies Meta<typeof LanguageToggle>;

export default meta;
type Story = StoryObj<typeof meta>;

export const Default: Story = {};

export const CustomClassName: Story = {
  args: {
    className: 'scale-125 shadow-glow-primary',
  },
};
