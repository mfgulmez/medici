import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { KapDisclosures, type KapDisclosureItem } from '../KapDisclosures';

describe('KapDisclosures Component', () => {
  it('renders loading skeleton with aria-busy when isKapLoading is true', () => {
    const { container } = render(<KapDisclosures isKapLoading={true} />);
    const busyContainer = container.querySelector('[aria-busy="true"]');
    expect(busyContainer).toBeInTheDocument();
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders error state and triggers onRetry when retry button is clicked', () => {
    const handleRetry = vi.fn();
    render(
      <KapDisclosures
        isError={true}
        error={new Error('KAP verisi alınamadı')}
        onRetry={handleRetry}
      />
    );

    expect(screen.getByText('Veri Yüklenemedi')).toBeInTheDocument();
    expect(screen.getByText('KAP verisi alınamadı')).toBeInTheDocument();
    const retryButton = screen.getByRole('button', { name: /tekrar dene|yeniden dene/i });
    expect(retryButton).toBeInTheDocument();
    fireEvent.click(retryButton);
    expect(handleRetry).toHaveBeenCalledTimes(1);
  });

  it('renders empty state when kapDisclosures is empty array', () => {
    render(<KapDisclosures kapDisclosures={[]} isKapLoading={false} />);
    expect(screen.getByText('KAP Bildirimi Yok')).toBeInTheDocument();
    expect(
      screen.getByText('Yeni KAP analizi oluştuğunda burada listelenecektir.')
    ).toBeInTheDocument();
  });

  it('renders empty state when kapDisclosures is null or undefined without loading', () => {
    render(<KapDisclosures kapDisclosures={null} isKapLoading={false} />);
    expect(screen.getByText('KAP Bildirimi Yok')).toBeInTheDocument();
  });

  it('renders disclosure item details with company code, publish date, subject and summary', () => {
    const mockDisclosures: KapDisclosureItem[] = [
      {
        stock_code: 'THYAO',
        publish_date: '2026-09-22T08:30:00Z',
        subject: 'Yeni Uçak Alımı ve Filo Genişleme Planı',
        summary_tr: 'Türk Hava Yolları 15 adet yeni nesil yolcu uçağı alımı için anlaşmaya vardı.',
      },
    ];

    render(<KapDisclosures kapDisclosures={mockDisclosures} isKapLoading={false} />);

    expect(screen.getByText('THYAO')).toBeInTheDocument();
    expect(screen.getByText('Yeni Uçak Alımı ve Filo Genişleme Planı')).toBeInTheDocument();
    expect(
      screen.getByText(
        'Türk Hava Yolları 15 adet yeni nesil yolcu uçağı alımı için anlaşmaya vardı.'
      )
    ).toBeInTheDocument();
    expect(
      screen.getByRole('button', { name: /THYAO KAP Bildirimini Görüntüle/i })
    ).toBeInTheDocument();
  });

  it('falls back to summary when summary_tr is not provided', () => {
    const mockDisclosures: KapDisclosureItem[] = [
      {
        stock_code: 'EREGL',
        publish_date: '2026-09-22T09:00:00Z',
        subject: 'Temettü Dağıtım Kararı',
        summary: 'Yönetim Kurulu hisse başına net 2.50 TL temettü teklifini onayladı.',
      },
    ];

    render(<KapDisclosures kapDisclosures={mockDisclosures} isKapLoading={false} />);
    expect(
      screen.getByText('Yönetim Kurulu hisse başına net 2.50 TL temettü teklifini onayladı.')
    ).toBeInTheDocument();
  });

  it('renders appropriate sentiment badges for POSITIVE, NEGATIVE, and neutral', () => {
    const mockDisclosures: KapDisclosureItem[] = [
      {
        stock_code: 'FROTO',
        publish_date: '2026-09-22T09:00:00Z',
        subject: 'Kapasite Artışı',
        sentiment: 'POSITIVE',
        summary: 'Fabrika yatırımı planlanıyor.',
      },
      {
        stock_code: 'KRDMD',
        publish_date: '2026-09-22T10:00:00Z',
        subject: 'Planlı Bakım Duruşu',
        sentiment: 'NEGATIVE',
        summary: 'Üretime 2 hafta ara verilecek.',
      },
      {
        stock_code: 'SISE',
        publish_date: '2026-09-22T11:00:00Z',
        subject: 'Genel Kurul Bilgilendirmesi',
        sentiment: 'NEUTRAL',
        summary: 'Olağan genel kurul toplantısı tarihi açıklandı.',
      },
    ];

    render(<KapDisclosures kapDisclosures={mockDisclosures} isKapLoading={false} />);

    expect(screen.getByText('POSITIVE')).toBeInTheDocument();
    expect(screen.getByText('NEGATIVE')).toBeInTheDocument();
    expect(screen.getByText('NEUTRAL')).toBeInTheDocument();
  });

  it('handles item click and keyboard navigation (Enter, Space)', () => {
    const mockDisclosures: KapDisclosureItem[] = [
      {
        stock_code: 'GARAN',
        publish_date: '2026-09-22T08:00:00Z',
        subject: 'Sermaye Artırımı',
        summary: 'Bedelsiz sermaye artırımı.',
      },
    ];

    const handleClick = vi.fn();
    render(
      <KapDisclosures
        kapDisclosures={mockDisclosures}
        isKapLoading={false}
        onKapClick={handleClick}
      />
    );

    const disclosureButton = screen.getByRole('button', {
      name: /GARAN KAP Bildirimini Görüntüle/i,
    });

    // 1. Mouse click
    fireEvent.click(disclosureButton);
    expect(handleClick).toHaveBeenCalledTimes(1);
    expect(handleClick).toHaveBeenCalledWith(mockDisclosures[0]);

    // 2. Keyboard Enter
    fireEvent.keyDown(disclosureButton, { key: 'Enter', code: 'Enter' });
    expect(handleClick).toHaveBeenCalledTimes(2);

    // 3. Keyboard Space
    fireEvent.keyDown(disclosureButton, { key: ' ', code: 'Space' });
    expect(handleClick).toHaveBeenCalledTimes(3);

    // 4. Other key (Escape, ArrowDown) should not invoke callback
    fireEvent.keyDown(disclosureButton, { key: 'ArrowDown', code: 'ArrowDown' });
    expect(handleClick).toHaveBeenCalledTimes(3);
  });

  it('does not throw when clicking item without onKapClick handler', () => {
    const mockDisclosures: KapDisclosureItem[] = [
      {
        stock_code: 'ASELS',
        publish_date: '2026-09-22T08:00:00Z',
        subject: 'Yeni Sözleşme',
        summary: 'Savunma Sanayii Başkanlığı ile anlaşma.',
      },
    ];

    render(<KapDisclosures kapDisclosures={mockDisclosures} isKapLoading={false} />);
    const disclosureButton = screen.getByRole('button', {
      name: /ASELS KAP Bildirimini Görüntüle/i,
    });

    expect(() => fireEvent.click(disclosureButton)).not.toThrow();
    expect(() => fireEvent.keyDown(disclosureButton, { key: 'Enter' })).not.toThrow();
  });
});
