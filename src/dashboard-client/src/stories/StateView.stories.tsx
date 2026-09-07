import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { StateView } from '../components/ui/StateView';
import { Button } from '../components/ui/Button';
import { Plus } from 'lucide-react';

const meta: Meta<typeof StateView> = {
  title: 'UI/StateView',
  component: StateView,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof StateView>;

export const DataState: Story = {
  args: {
    isLoading: false,
    isError: false,
    isEmpty: false,
    children: (
      <div className="border-border-card bg-surface-card rounded-xl border p-6">
        <h3 className="font-heading text-text-main text-base font-bold">
          Strateji Performans Verileri
        </h3>
        <p className="text-text-muted mt-1 text-xs">
          Toplam 14 işlem gerçekleştirildi, Sharpe Oranı: 1.84
        </p>
      </div>
    ),
  },
};

export const LoadingState: Story = {
  args: {
    isLoading: true,
    children: <div>İçerik</div>,
  },
};

export const ErrorStateWithRetry: Story = {
  args: {
    isError: true,
    error: 'Piyasa veri sağlayıcısı bağlantısı zaman aşımına uğradı (ETIMEDOUT).',
    onRetry: () => alert('Yeniden deneme başlatıldı.'),
    children: <div>İçerik</div>,
  },
};

export const EmptyStateWithAction: Story = {
  args: {
    isEmpty: true,
    emptyTitle: 'Aktif Pozisyon Bulunamadı',
    emptyMessage: 'Portföyünüzde henüz açık bir hisse senedi veya fon pozisyonu bulunmuyor.',
    emptyAction: (
      <Button variant="primary" size="sm" onClick={() => alert('Emir penceresi açıldı')}>
        <Plus className="mr-1.5 h-3.5 w-3.5" />
        İlk İşlemini Gerçekleştir
      </Button>
    ),
    children: <div>İçerik</div>,
  },
};
