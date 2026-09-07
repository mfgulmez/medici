import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import * as Sentry from '@sentry/react';
import { WidgetErrorBoundary } from '../WidgetErrorBoundary';

vi.mock('@sentry/react', () => ({
  captureException: vi.fn(),
}));

const FaultyComponent = ({ shouldThrow }: { shouldThrow: boolean }) => {
  if (shouldThrow) {
    throw new Error('Test rendering explosion');
  }
  return <div>Healthy Widget Content</div>;
};

describe('WidgetErrorBoundary', () => {
  beforeEach(() => {
    vi.clearAllMocks();
  });

  it('renders children when no error occurs', () => {
    render(
      <WidgetErrorBoundary title="Portföy Test">
        <FaultyComponent shouldThrow={false} />
      </WidgetErrorBoundary>
    );

    expect(screen.getByText('Healthy Widget Content')).toBeInTheDocument();
    expect(Sentry.captureException).not.toHaveBeenCalled();
  });

  it('traps error, renders localized fallback, and calls onRetry when clicked', () => {
    let shouldThrow = true;
    const onRetry = vi.fn(() => {
      shouldThrow = false;
    });
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <WidgetErrorBoundary title="Aktif Sinyaller" onRetry={onRetry}>
        <FaultyComponent shouldThrow={shouldThrow} />
      </WidgetErrorBoundary>
    );

    expect(screen.getByText('Aktif Sinyaller Yüklenemedi')).toBeInTheDocument();
    expect(screen.getByText(/Diğer modüller çalışmaya devam ediyor/)).toBeInTheDocument();

    expect(Sentry.captureException).toHaveBeenCalledTimes(1);
    expect(Sentry.captureException).toHaveBeenCalledWith(
      expect.any(Error),
      expect.objectContaining({
        tags: { widget: 'Aktif Sinyaller' },
        extra: expect.objectContaining({
          componentStack: expect.any(String),
        }),
      })
    );

    const retryBtn = screen.getByRole('button', { name: /Yeniden Dene/i });
    expect(retryBtn).toBeInTheDocument();

    fireEvent.click(retryBtn);
    expect(onRetry).toHaveBeenCalledTimes(1);
    spy.mockRestore();
  });

  it('resets error state when resetKeys change', () => {
    const spy = vi.spyOn(console, 'error').mockImplementation(() => {});

    const { rerender } = render(
      <WidgetErrorBoundary title="Aktif Sinyaller" resetKeys={[1]}>
        <FaultyComponent shouldThrow={true} />
      </WidgetErrorBoundary>
    );

    expect(screen.getByText('Aktif Sinyaller Yüklenemedi')).toBeInTheDocument();

    // Rerender with changed resetKeys and healthy component
    rerender(
      <WidgetErrorBoundary title="Aktif Sinyaller" resetKeys={[2]}>
        <FaultyComponent shouldThrow={false} />
      </WidgetErrorBoundary>
    );

    expect(screen.getByText('Healthy Widget Content')).toBeInTheDocument();
    spy.mockRestore();
  });
});
