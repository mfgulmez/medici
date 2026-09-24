import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { SyncModal } from '../SyncModal';
import * as useSyncHooks from '../../../hooks/useSync';

vi.mock('../../../hooks/useSync', () => ({
  useBrowserSync: vi.fn(() => ({ mutateAsync: vi.fn(), isPending: false })),
  usePasteSync: vi.fn(() => ({ mutateAsync: vi.fn(), isPending: false })),
  useEmailSync: vi.fn(() => ({ mutateAsync: vi.fn(), isPending: false })),
  usePendingTrades: vi.fn(() => ({ data: [] })),
  useApproveTrade: vi.fn(() => ({ mutate: vi.fn(), isPending: false })),
  useRejectTrade: vi.fn(() => ({ mutate: vi.fn(), isPending: false })),
  useSyncStatus: vi.fn(() => ({ data: { is_syncing: false } })),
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
    const historyTab = screen.getByRole('tab', { name: /History|Geçmiş/i });
    fireEvent.click(historyTab);

    // Should NOT display "Invalid Date"
    expect(screen.queryByText('Invalid Date')).not.toBeInTheDocument();

    // Should display source and status
    expect(screen.getByText(/browser/i)).toBeInTheDocument();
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

    const historyTab = screen.getByRole('tab', { name: /History|Geçmiş/i });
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

    const historyTab = screen.getByRole('tab', { name: /History|Geçmiş/i });
    fireEvent.click(historyTab);

    expect(screen.queryByText('Invalid Date')).not.toBeInTheDocument();
    expect(screen.getByText('—')).toBeInTheDocument();
  });

  it('handles browser sync trigger', () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const mutateAsync = vi.fn();
    vi.mocked(useSyncHooks.useBrowserSync).mockReturnValue({
      mutateAsync,
      isPending: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const startBtn = screen.getByRole('button', { name: 'Senkronizasyonu Başlat' });
    fireEvent.click(startBtn);
    expect(mutateAsync).toHaveBeenCalled();
  });

  it('handles paste sync submission', () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const mutateAsync = vi.fn();
    vi.mocked(useSyncHooks.usePasteSync).mockReturnValue({ mutateAsync, isPending: false } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const pasteTab = screen.getByRole('tab', { name: /Paste|Yapıştır/i });
    fireEvent.click(pasteTab);

    const textarea = screen.getByLabelText(/İşCep Portföy Tablosunu Yapıştırın/i);
    fireEvent.change(textarea, { target: { value: 'GARAN 500 LOT' } });

    const submitBtn = screen.getByRole('button', { name: 'Verileri Ayrıştır ve Kaydet' });
    fireEvent.click(submitBtn);

    expect(mutateAsync).toHaveBeenCalledWith({ raw_text: 'GARAN 500 LOT', source: 'iscep' });
  });

  it('handles pending trade approval and rejection', () => {
    const queryClient = new QueryClient({ defaultOptions: { queries: { retry: false } } });
    const approveMutate = vi.fn();
    const rejectMutate = vi.fn();

    vi.mocked(useSyncHooks.usePendingTrades).mockReturnValue({
      data: [
        {
          id: 101,
          asset_code: 'KCHOL',
          action: 'BUY',
          quantity: 200,
          price: 220.5,
          source: 'email',
          notes: 'Test note',
        },
      ],
    } as any);
    vi.mocked(useSyncHooks.useApproveTrade).mockReturnValue({
      mutate: approveMutate,
      isPending: false,
    } as any);
    vi.mocked(useSyncHooks.useRejectTrade).mockReturnValue({
      mutate: rejectMutate,
      isPending: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <SyncModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const pendingTab = screen.getByRole('tab', { name: /Pending|Bekleyen/i });
    fireEvent.click(pendingTab);

    expect(screen.getByText('KCHOL')).toBeInTheDocument();

    const approveBtn = screen.getByRole('button', { name: 'Onayla' });
    fireEvent.click(approveBtn);
    expect(approveMutate).toHaveBeenCalledWith(101);

    const rejectBtn = screen.getByRole('button', { name: 'Reddet' });
    fireEvent.click(rejectBtn);
    expect(rejectMutate).toHaveBeenCalledWith(101);
  });
});
