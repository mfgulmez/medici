import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { Button } from '../components/ui/Button';
import { Play } from 'lucide-react';

const meta: Meta<typeof Button> = {
  title: 'UI/Button',
  component: Button,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['primary', 'secondary', 'danger', 'warning', 'ghost'],
    },
    size: {
      control: 'select',
      options: ['sm', 'md', 'lg'],
    },
    disabled: { control: 'boolean' },
    isLoading: { control: 'boolean' },
  },
};

export default meta;
type Story = StoryObj<typeof Button>;

export const Primary: Story = {
  args: {
    children: 'İşlem Başlat',
    variant: 'primary',
    size: 'md',
  },
};

export const Secondary: Story = {
  args: {
    children: 'İptal Et',
    variant: 'secondary',
    size: 'md',
  },
};

export const Danger: Story = {
  args: {
    children: 'Pozisyonu Kapat',
    variant: 'danger',
    size: 'md',
  },
};

export const Warning: Story = {
  args: {
    children: 'Optimizasyon Çalıştır',
    variant: 'warning',
    size: 'md',
  },
};

export const Ghost: Story = {
  args: {
    children: 'Filtreleri Temizle',
    variant: 'ghost',
    size: 'md',
  },
};

export const Loading: Story = {
  args: {
    children: 'Yükleniyor...',
    variant: 'primary',
    isLoading: true,
  },
};

export const WithIcon: Story = {
  args: {
    children: (
      <span className="flex items-center gap-2">
        <Play className="h-4 w-4" /> Backtest Başlat
      </span>
    ),
    variant: 'primary',
  },
};
