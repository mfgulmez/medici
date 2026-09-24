import React from 'react';
import { render, screen, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import axios from 'axios';
import { ValorTimeline, type ValorTimelineItem } from '../ValorTimeline';

function renderWithClient(ui: React.ReactElement) {
  const queryClient = new QueryClient({
    defaultOptions: {
      queries: {
        retry: false,
        gcTime: 0,
      },
    },
  });
  return render(<QueryClientProvider client={queryClient}>{ui}</QueryClientProvider>);
}

describe('ValorTimeline Component', () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it('renders loading skeleton while query is pending', () => {
    // Return a never-resolving promise to hold the loading state
    vi.spyOn(axios, 'get').mockReturnValue(new Promise(() => {}));

    const { container } = renderWithClient(<ValorTimeline />);

    expect(screen.getByText('Takas & Valör Zaman Çizelgesi')).toBeInTheDocument();
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('returns null when query encounters an error', async () => {
    vi.spyOn(axios, 'get').mockRejectedValue(new Error('Network error'));

    const { container } = renderWithClient(<ValorTimeline />);

    await waitFor(() => {
      expect(container.firstChild).toBeNull();
    });
  });

  it('returns null when timeline is empty array', async () => {
    vi.spyOn(axios, 'get').mockResolvedValue({ data: [] });

    const { container } = renderWithClient(<ValorTimeline />);

    await waitFor(() => {
      expect(container.firstChild).toBeNull();
    });
  });

  it('returns null when timeline is null or undefined', async () => {
    vi.spyOn(axios, 'get').mockResolvedValue({ data: null });

    const { container } = renderWithClient(<ValorTimeline />);

    await waitFor(() => {
      expect(container.firstChild).toBeNull();
    });
  });

  it('renders settlement timeline items for T+0 settled cash and T+1/T+2 receivables', async () => {
    const mockTimeline: ValorTimelineItem[] = [
      {
        date: '2026-09-23T00:00:00Z',
        lag: 'T+0',
        settled_amount: 125000,
        unsettled_receivables: 0,
        tickers: [],
      },
      {
        date: '2026-09-24T00:00:00Z',
        lag: 'T+1',
        settled_amount: 0,
        unsettled_receivables: 45000,
        tickers: ['THYAO', 'GARAN'],
      },
      {
        date: '2026-09-25T00:00:00Z',
        lag: 'T+2',
        settled_amount: 0,
        unsettled_receivables: 15200,
        tickers: ['ASELS'],
      },
    ];

    vi.spyOn(axios, 'get').mockResolvedValue({ data: mockTimeline });

    renderWithClient(<ValorTimeline />);

    // Verify main card header
    await waitFor(() => {
      expect(screen.getByText('Takas & Valör Zaman Çizelgesi (T+N)')).toBeInTheDocument();
    });
    expect(screen.getByText('BIST (T+2) / TEFAS (T+1..3)')).toBeInTheDocument();

    // Verify T+0 card (Settled cash)
    expect(screen.getByText('T+0')).toBeInTheDocument();
    expect(screen.getByText('Kullanılabilir Nakit')).toBeInTheDocument();
    expect(screen.getByText(/125\.000/)).toBeInTheDocument();

    // Verify T+1 card (Receivables)
    expect(screen.getByText('T+1')).toBeInTheDocument();
    expect(screen.getAllByText('Beklenen Takas').length).toBe(2);
    expect(screen.getByText(/45\.000/)).toBeInTheDocument();
    expect(screen.getByText('THYAO, GARAN')).toBeInTheDocument();

    // Verify T+2 card (Receivables)
    expect(screen.getByText('T+2')).toBeInTheDocument();
    expect(screen.getByText(/15\.200/)).toBeInTheDocument();
    expect(screen.getByText('ASELS')).toBeInTheDocument();
  });

  it('renders non-T0 item without receivables or tickers', async () => {
    const mockTimeline: ValorTimelineItem[] = [
      {
        date: '2026-09-26T00:00:00Z',
        lag: 'T+3',
        settled_amount: 0,
        unsettled_receivables: 0,
        tickers: [],
      },
    ];

    vi.spyOn(axios, 'get').mockResolvedValue({ data: mockTimeline });

    renderWithClient(<ValorTimeline />);

    await waitFor(() => {
      expect(screen.getByText('T+3')).toBeInTheDocument();
    });
    expect(screen.getByText('Beklenen Takas')).toBeInTheDocument();
  });
});
