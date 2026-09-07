import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { WidgetErrorBoundary } from '../components/ui/WidgetErrorBoundary';

const meta: Meta<typeof WidgetErrorBoundary> = {
  title: 'UI/WidgetErrorBoundary',
  component: WidgetErrorBoundary,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof WidgetErrorBoundary>;

function CrashingWidget({ fail }: { fail: boolean }) {
  if (fail) {
    throw new Error('Sinyal akış verisi ayrıştırılamadı (Malformed WebSocket frame)');
  }
  return (
    <div className="border-border-card bg-surface-card rounded-xl border p-6">
      <h3 className="font-heading text-text-main text-sm font-bold">Canlı Sinyal Widgetı</h3>
      <p className="text-text-muted mt-1 text-xs">Son sinyal: THYAO [AL] @ 312.50 TL</p>
    </div>
  );
}

export const HealthyWidget: Story = {
  render: () => (
    <WidgetErrorBoundary title="Sinyal Widgetı">
      <CrashingWidget fail={false} />
    </WidgetErrorBoundary>
  ),
};

function CrashedWidgetWithRetryStory() {
  const [hasError, setHasError] = useState(true);

  return (
    <div className="mx-auto max-w-md space-y-4">
      <div className="text-text-muted text-center text-xs">
        İzole hata alanı: Widget çöktüğünde tüm ekran yerine sadece ilgili widget hata gösterir.
      </div>
      <WidgetErrorBoundary title="Sinyal Akışı" onRetry={() => setHasError(false)}>
        <CrashingWidget fail={hasError} />
      </WidgetErrorBoundary>
    </div>
  );
}

export const CrashedWidgetWithRetry: Story = {
  render: () => <CrashedWidgetWithRetryStory />,
};
