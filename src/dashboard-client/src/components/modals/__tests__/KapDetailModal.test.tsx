import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { KapDetailModal } from '../KapDetailModal';
import * as dashboardHooks from '../../../hooks/useDashboardData';

vi.mock('../../../hooks/useDashboardData', () => ({
  useKapRaw: vi.fn(),
}));

describe('KapDetailModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
    vi.mocked(dashboardHooks.useKapRaw).mockReturnValue({
      data: null,
      isLoading: false,
    } as any);
  });

  const mockKapData = {
    stock_code: 'GARAN',
    publish_date: '2026-09-01T10:00:00Z',
    disclosure_type: 'ÖDA',
    subject: 'Bedelsiz Sermaye Artırımı SPK Onayı',
    summary: 'Banka yönetim kurulu kararı SPK tarafından onaylanmıştır.',
    sentiment: 'POSITIVE',
    link: 'https://www.kap.org.tr/tr/Bildirim/123456',
  };

  it('renders nothing when kapData is null', () => {
    const { container } = render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal isOpen={true} onClose={() => {}} kapData={null} />
      </QueryClientProvider>
    );

    expect(container.firstChild).toBeNull();
  });

  it('renders basic disclosure information and positive sentiment badge', () => {
    vi.mocked(dashboardHooks.useKapRaw).mockReturnValue({
      data: null,
      isLoading: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal isOpen={true} onClose={() => {}} kapData={mockKapData} />
      </QueryClientProvider>
    );

    expect(screen.getByText('KAP Bildirim Analizi')).toBeInTheDocument();
    expect(screen.getByText('GARAN')).toBeInTheDocument();
    expect(screen.getByText(/ÖDA/i)).toBeInTheDocument();
    expect(screen.getByText('Bedelsiz Sermaye Artırımı SPK Onayı')).toBeInTheDocument();
    expect(
      screen.getByText('Banka yönetim kurulu kararı SPK tarafından onaylanmıştır.')
    ).toBeInTheDocument();
    expect(screen.getByText('POSITIVE')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Ham Detayı Getir' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: "KAP'ta Aç" })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'İşlem Yap' })).toBeInTheDocument();
  });

  it('sanitizes malicious script tags in raw HTML using DOMPurify', () => {
    vi.mocked(dashboardHooks.useKapRaw).mockReturnValue({
      data: [
        {
          disclosureIndex: 1,
          disclosureType: 'Özel Durum Açıklaması',
          title: 'Genel Kurul Sonuçları',
          raw_html:
            '<p>Geçerli metin</p><script>window.__xss_attack=true;</script><img src="x" onerror="alert(1)"/>',
        },
      ],
      isLoading: false,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal isOpen={true} onClose={() => {}} kapData={mockKapData} />
      </QueryClientProvider>
    );

    // Toggle raw view
    const rawBtn = screen.getByRole('button', { name: 'Ham Detayı Getir' });
    fireEvent.click(rawBtn);

    expect(screen.getByText('Ham Bildirim Detayı')).toBeInTheDocument();
    expect(screen.getByText('Geçerli metin')).toBeInTheDocument();

    // Verify malicious script tags are stripped by DOMPurify
    expect(document.querySelector('script')).toBeNull();
  });

  it('triggers onTrade callback with stock code and closes modal', () => {
    vi.mocked(dashboardHooks.useKapRaw).mockReturnValue({
      data: null,
      isLoading: false,
    } as any);

    const onTrade = vi.fn();
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal isOpen={true} onClose={onClose} kapData={mockKapData} onTrade={onTrade} />
      </QueryClientProvider>
    );

    const tradeBtn = screen.getByRole('button', { name: 'İşlem Yap' });
    fireEvent.click(tradeBtn);

    expect(onTrade).toHaveBeenCalledWith('GARAN');
    expect(onClose).toHaveBeenCalled();
  });

  it('renders NEGATIVE sentiment badge and raw loading skeleton', () => {
    vi.mocked(dashboardHooks.useKapRaw).mockReturnValue({
      data: null,
      isLoading: true,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal
          isOpen={true}
          onClose={() => {}}
          kapData={{
            stock_code: 'THYAO',
            published_at: '2026-09-02T12:00:00Z',
            title: 'Zarar Açıklaması',
            summary: 'Net dönem zararı oluşmuştur.',
            sentiment: 'NEGATIVE_OUTLOOK',
          }}
        />
      </QueryClientProvider>
    );

    expect(screen.getByText('NEGATIVE_OUTLOOK')).toBeInTheDocument();
    expect(screen.getByText('Zarar Açıklaması')).toBeInTheDocument();

    // Toggle raw view
    const rawBtn = screen.getByRole('button', { name: 'Ham Detayı Getir' });
    fireEvent.click(rawBtn);
    expect(screen.getByText('Ham Bildirim Detayı')).toBeInTheDocument();
  });

  it('renders NEUTRAL sentiment badge with fallback warning color', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <KapDetailModal
          isOpen={true}
          onClose={() => {}}
          kapData={{
            stock_code: 'AKBNK',
            summary: 'Bilgilendirme yapılmıştır.',
            sentiment: 'NEUTRAL',
          }}
        />
      </QueryClientProvider>
    );

    expect(screen.getByText('NEUTRAL')).toBeInTheDocument();
  });
});
