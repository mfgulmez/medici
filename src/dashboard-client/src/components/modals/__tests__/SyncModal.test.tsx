import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SyncModal } from '../SyncModal';
import * as useSyncHooks from '../../../hooks/useSync';

vi.mock('../../../hooks/useSync', () => ({
  useBrowserSync: () => ({ mutateAsync: vi.fn(), isPending: false }),
  usePasteSync: () => ({ mutateAsync: vi.fn(), isPending: false }),
  useEmailSync: () => ({ mutateAsync: vi.fn(), isPending: false }),
  usePendingTrades: () => ({ data: [] }),
  useApproveTrade: () => ({ mutate: vi.fn(), isPending: false }),
  useRejectTrade: () => ({ mutate: vi.fn(), isPending: false }),
  useSyncStatus: () => ({ data: { is_syncing: false } }),
  useSyncHistory: vi.fn(),
}));

describe('SyncModal History Tab', () => {
  it('renders valid formatted date from sync history backend payload with started_at', () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(useSyncHooks.useSyncHistory).mockReturnValue({
      data: [
        {
          id: 1,
          source: 'browser',
          status: 'success',
          started_at: '2026-09-01T09:30:00Z',
          completed_at: '2026-09-01T09:30:05Z',
          summary: 'Sync OK',
          error_detail: null,
        },
      ],
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    // Click on History tab
    const historyTab = screen.getByRole('tab', { name: /History/i });
    fireEvent.click(historyTab);

    // Should NOT display "Invalid Date"
    expect(screen.queryByText('Invalid Date')).not.toBeInTheDocument();

    // Should display source and status
    expect(screen.getByText('Browser')).toBeInTheDocument();
    expect(screen.getByText('success')).toBeInTheDocument();

    // Should format the date properly
    const expectedFormatted = new Date('2026-09-01T09:30:00Z').toLocaleString('tr-TR');
    expect(screen.getByText(expectedFormatted)).toBeInTheDocument();
  });

  it('renders valid formatted date when payload uses timestamp field', () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(useSyncHooks.useSyncHistory).mockReturnValue({
      data: [
        {
          id: 2,
          source: 'copy_paste',
          status: 'success',
          timestamp: '2026-09-01T08:15:00Z',
        },
      ],
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const historyTab = screen.getByRole('tab', { name: /History/i });
    fireEvent.click(historyTab);

    expect(screen.queryByText('Invalid Date')).not.toBeInTheDocument();
    const expectedFormatted = new Date('2026-09-01T08:15:00Z').toLocaleString('tr-TR');
    expect(screen.getByText(expectedFormatted)).toBeInTheDocument();
  });

  it('gracefully handles missing or invalid date strings without crashing or displaying Invalid Date', () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    vi.mocked(useSyncHooks.useSyncHistory).mockReturnValue({
      data: [
        {
          id: 3,
          source: 'browser',
          status: 'failed',
          started_at: 'not-a-valid-date',
        },
      ],
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const historyTab = screen.getByRole('tab', { name: /History/i });
    fireEvent.click(historyTab);

    expect(screen.queryByText('Invalid Date')).not.toBeInTheDocument();
    expect(screen.getByText('—')).toBeInTheDocument();
  });
});
