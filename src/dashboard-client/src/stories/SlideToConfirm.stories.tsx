import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { SlideToConfirm } from '../components/ui/SlideToConfirm';

const meta: Meta<typeof SlideToConfirm> = {
  title: 'UI/SlideToConfirm',
  component: SlideToConfirm,
  tags: ['autodocs'],
  argTypes: {
    variant: {
      control: 'select',
      options: ['danger', 'warning', 'primary'],
    },
    isLoading: { control: 'boolean' },
    label: { control: 'text' },
  },
};

export default meta;
type Story = StoryObj<typeof SlideToConfirm>;

function DangerKillSwitchStory() {
  const [confirmed, setConfirmed] = useState(false);

  return (
    <div className="mx-auto w-full max-w-md space-y-4 p-4">
      <SlideToConfirm
        variant="danger"
        label="Acil Durdurmak İçin Sağa Kaydırın"
        confirmLabel="Tüm Emirler İptal Edildi!"
        onConfirm={async () => {
          await new Promise((res) => setTimeout(res, 800));
          setConfirmed(true);
        }}
      />
      {confirmed && (
        <div className="border-danger-border bg-danger-muted text-danger rounded-xl border p-3 text-center text-xs font-semibold">
          Acil Durdurma Tetiklendi! Tüm açık pozisyonlar korumaya alındı.
        </div>
      )}
    </div>
  );
}

export const DangerKillSwitch: Story = {
  render: () => <DangerKillSwitchStory />,
};

export const WarningOptimization: Story = {
  args: {
    variant: 'warning',
    label: 'Optimizasyon Başlatmak İçin Kaydırın',
    confirmLabel: 'Hesaplanıyor...',
    onConfirm: () => alert('Optimizasyon Başlatıldı'),
  },
  decorators: [
    (Story) => (
      <div className="mx-auto w-full max-w-md p-4">
        <Story />
      </div>
    ),
  ],
};

export const PrimaryTradeExecution: Story = {
  args: {
    variant: 'primary',
    label: 'İşlemi Onaylamak İçin Kaydırın',
    confirmLabel: 'Emir İletildi',
    onConfirm: () => alert('Emir İletildi'),
  },
  decorators: [
    (Story) => (
      <div className="mx-auto w-full max-w-md p-4">
        <Story />
      </div>
    ),
  ],
};

export const LoadingState: Story = {
  args: {
    variant: 'danger',
    isLoading: true,
    onConfirm: () => {},
  },
  decorators: [
    (Story) => (
      <div className="mx-auto w-full max-w-md p-4">
        <Story />
      </div>
    ),
  ],
};
