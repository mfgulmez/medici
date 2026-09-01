import React from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { Card, CardValue } from '../components/ui/Card';
import { Button } from '../components/ui/Button';

const meta: Meta<typeof Card> = {
  title: 'UI/Card',
  component: Card,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof Card>;

export const Default: Story = {
  args: {
    title: 'Portföy Özeti',
    children: (
      <div className="space-y-4">
        <p className="text-text-secondary text-sm">
          Portföyünüzün toplam büyüklüğü ve son 24 saatlik getiri oranları aşağıda listelenmiştir.
        </p>
      </div>
    ),
  },
};

export const KPIMetrics: Story = {
  render: () => (
    <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
      <Card title="Toplam Portföy Değeri">
        <CardValue subtitle="+%23.8 (Son 1 Ay)" subtitleColor="text-green-400">
          ₺2.450.850
        </CardValue>
      </Card>
      <Card title="Toplam Kâr / Zarar">
        <CardValue subtitle="+%14.2 (Net Kâr)" subtitleColor="text-green-400">
          ₺470.850
        </CardValue>
      </Card>
      <Card title="Nakit Bakiye">
        <CardValue subtitle="-%2.1 (Bekleyen Emirler)" subtitleColor="text-yellow-400">
          ₺867.850
        </CardValue>
      </Card>
    </div>
  ),
};

export const WithAction: Story = {
  args: {
    title: 'Aktif Sinyaller',
    titleAction: (
      <Button size="sm" variant="ghost">
        Tümünü Gör
      </Button>
    ),
    children: (
      <div className="text-text-secondary py-4 text-sm">
        Şu anda takip edilen 3 aktif alım sinyali mevcut.
      </div>
    ),
  },
};
