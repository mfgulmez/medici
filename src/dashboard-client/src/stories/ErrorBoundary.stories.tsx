import React, { useState } from 'react';
import type { Meta, StoryObj } from '@storybook/react';
import { ErrorBoundary } from '../components/ui/ErrorBoundary';
import { Button } from '../components/ui/Button';

const meta: Meta<typeof ErrorBoundary> = {
  title: 'UI/ErrorBoundary',
  component: ErrorBoundary,
  tags: ['autodocs'],
};

export default meta;
type Story = StoryObj<typeof ErrorBoundary>;

function BuggyComponent({ shouldThrow }: { shouldThrow: boolean }) {
  if (shouldThrow) {
    throw new Error('Simulated runtime exception: Uncaught TypeError in FinancialEngine.eval()');
  }
  return (
    <div className="border-success-border bg-surface-card rounded-xl border p-6 text-center">
      <h4 className="font-heading text-success text-base font-bold">Sistem Sorunsuz Çalışıyor</h4>
      <p className="text-text-muted mt-1 text-xs">
        Tüm modüller aktif ve telemetri bağlantısı kuruldu.
      </p>
    </div>
  );
}

export const Healthy: Story = {
  render: () => (
    <ErrorBoundary>
      <BuggyComponent shouldThrow={false} />
    </ErrorBoundary>
  ),
};

function TriggerErrorStory() {
  const [crash, setCrash] = useState(false);

  return (
    <div className="space-y-4">
      {!crash && (
        <div className="flex justify-center">
          <Button variant="danger" size="sm" onClick={() => setCrash(true)}>
            Simüle Edilmiş Çökme Tetikle
          </Button>
        </div>
      )}
      <ErrorBoundary>
        <BuggyComponent shouldThrow={crash} />
      </ErrorBoundary>
    </div>
  );
}

export const TriggerError: Story = {
  render: () => <TriggerErrorStory />,
};
