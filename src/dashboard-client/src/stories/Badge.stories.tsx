import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { Badge } from '../components/ui/Badge';
import { ShieldCheck, TrendingUp, AlertTriangle, Sparkles } from 'lucide-react';

const meta: Meta<typeof Badge> = {
  title: 'UI/Badge',
  component: Badge,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['primary', 'success', 'danger', 'warning', 'info', 'purple', 'neon', 'neutral'],
    },
    size: {
      control: 'select',
      options: ['sm', 'md'],
    },
  },
};

export default meta;
type Story = StoryObj<typeof Badge>;

export const Primary: Story = {
  args: {
    children: 'BIST 100',
    variant: 'primary',
    size: 'md',
  },
};

export const Success: Story = {
  args: {
    children: 'AL (BUY)',
    variant: 'success',
    size: 'md',
    icon: <TrendingUp className="h-3 w-3" />,
  },
};

export const Danger: Story = {
  args: {
    children: 'SAT (SELL)',
    variant: 'danger',
    size: 'md',
  },
};

export const Warning: Story = {
  args: {
    children: 'Risk Uyarısı',
    variant: 'warning',
    size: 'md',
    icon: <AlertTriangle className="h-3 w-3" />,
  },
};

export const Info: Story = {
  args: {
    children: 'TEFAS Fonu',
    variant: 'info',
    size: 'md',
  },
};

export const Purple: Story = {
  args: {
    children: 'Kurumsal',
    variant: 'purple',
    size: 'md',
  },
};

export const Neon: Story = {
  args: {
    children: 'AI Agent Alpha',
    variant: 'neon',
    size: 'md',
    icon: <Sparkles className="h-3 w-3" />,
  },
};

export const Neutral: Story = {
  args: {
    children: 'T+2 Valör',
    variant: 'neutral',
    size: 'sm',
  },
};

export const AllVariants: Story = {
  render: () => (
    <div className="flex flex-wrap items-center gap-3">
      <Badge variant="primary">Primary</Badge>
      <Badge variant="success" icon={<ShieldCheck className="h-3 w-3" />}>
        Success
      </Badge>
      <Badge variant="danger">Danger</Badge>
      <Badge variant="warning">Warning</Badge>
      <Badge variant="info">Info</Badge>
      <Badge variant="purple">Purple</Badge>
      <Badge variant="neon">Neon</Badge>
      <Badge variant="neutral">Neutral</Badge>
    </div>
  ),
};
