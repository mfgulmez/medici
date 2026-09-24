import React from 'react';
import { render, screen, fireEvent } from '@testing-library/react';
import { describe, it, expect, vi } from 'vitest';
import { TradeHistoryTable, type TradeItem } from '../TradeHistoryTable';

describe('TradeHistoryTable Component', () => {
  it('renders loading skeleton with aria-busy when isTradesLoading is true', () => {
    const { container } = render(<TradeHistoryTable isTradesLoading={true} />);
    const busyContainer = container.querySelector('[aria-busy="true"]');
    expect(busyContainer).toBeInTheDocument();
    expect(container.querySelectorAll('.animate-pulse').length).toBeGreaterThan(0);
  });

  it('renders error state and invokes onRetry callback when retry button is clicked', () => {
    const handleRetry = vi.fn();
    render(
      <TradeHistoryTable
        isError={true}
        error={new Error('İşlem geçmişi yüklenirken hata oluştu')}
        onRetry={handleRetry}
      />
    );

    expect(screen.getByText(/hata/i)).toBeInTheDocument();
    const retryButton = screen.getByRole('button', { name: /tekrar dene|yeniden dene/i });
    expect(retryButton).toBeInTheDocument();
    fireEvent.click(retryButton);
    expect(handleRetry).toHaveBeenCalledTimes(1);
  });

  it('renders empty state when trades array is empty', () => {
    render(<TradeHistoryTable trades={[]} isTradesLoading={false} />);
    expect(screen.getByText('İşlem Geçmişi Yok')).toBeInTheDocument();
    expect(
      screen.getByText('Henüz gerçekleşmiş bir alım-satım işlemi bulunmamaktadır.')
    ).toBeInTheDocument();
  });

  it('renders empty state when trades prop is null or undefined without loading', () => {
    render(<TradeHistoryTable trades={null} isTradesLoading={false} />);
    expect(screen.getByText('İşlem Geçmişi Yok')).toBeInTheDocument();
  });

  it('renders desktop table and mobile list with accurate trade data and badges', () => {
    const mockTrades: TradeItem[] = [
      {
        timestamp: '2026-09-20T10:30:00Z',
        asset_code: 'THYAO',
        action: 'BUY',
        quantity: 100,
        price: 285.5,
        total_amount: 28550,
      },
      {
        timestamp: '2026-09-21T14:15:00Z',
        asset_code: 'GARAN',
        action: 'SELL',
        quantity: 50,
        price: 110.0,
      },
    ];

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);

    // Table elements
    const table = screen.getByRole('table', { name: 'Gerçekleşen Emir Listesi' });
    expect(table).toBeInTheDocument();
    expect(screen.getByText('Tarih')).toBeInTheDocument();
    expect(screen.getByText('Varlık')).toBeInTheDocument();
    expect(screen.getByText('İşlem')).toBeInTheDocument();
    expect(screen.getByText('Miktar')).toBeInTheDocument();
    expect(screen.getByText('Fiyat')).toBeInTheDocument();
    expect(screen.getByText('Toplam (Hacim)')).toBeInTheDocument();

    // Mobile list elements
    const mobileList = screen.getByRole('list', { name: 'Gerçekleşen Emir Listesi' });
    expect(mobileList).toBeInTheDocument();
    const listItems = screen.getAllByRole('listitem');
    expect(listItems.length).toBe(2);

    // Verify asset codes and badges
    expect(screen.getAllByText('THYAO').length).toBeGreaterThan(0);
    expect(screen.getAllByText('GARAN').length).toBeGreaterThan(0);
    expect(screen.getAllByText('BUY').length).toBeGreaterThan(0);
    expect(screen.getAllByText('SELL').length).toBeGreaterThan(0);
  });

  it('correctly calculates total amount when total_amount is omitted', () => {
    const mockTrades: TradeItem[] = [
      {
        timestamp: '2026-09-20T10:00:00Z',
        asset_code: 'ASELS',
        action: 'BUY',
        quantity: 200,
        price: 60.0,
      },
    ];

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);

    // 200 * 60 = 12000 => formatted as ₺12.000,00 or 12.000 in Turkish locale
    expect(screen.getAllByText(/12\.000/i).length).toBeGreaterThan(0);
  });

  it('supports symbol fallback when asset_code is missing', () => {
    const mockTrades: TradeItem[] = [
      {
        timestamp: '2026-09-20T10:00:00Z',
        symbol: 'KCHOL',
        action: 'BUY',
        quantity: 10,
        price: 180.0,
      },
    ];

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);
    expect(screen.getAllByText('KCHOL').length).toBeGreaterThan(0);
  });

  it('supports alternative date fields like trade_date, date, and created_at', () => {
    const mockTrades: TradeItem[] = [
      {
        trade_date: '2026-09-18T10:00:00Z',
        asset_code: 'SISE',
        action: 'BUY',
        quantity: 10,
        price: 45.0,
      },
      {
        created_at: '2026-09-19T10:00:00Z',
        asset_code: 'BIMAS',
        action: 'SELL',
        quantity: 5,
        price: 490.0,
      },
    ];

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);
    expect(screen.getAllByText('SISE').length).toBeGreaterThan(0);
    expect(screen.getAllByText('BIMAS').length).toBeGreaterThan(0);
  });

  it('handles pagination correctly when trades count exceeds 5', () => {
    const mockTrades: TradeItem[] = Array.from({ length: 8 }, (_, idx) => ({
      timestamp: `2026-09-0${idx + 1}T10:00:00Z`,
      asset_code: `STK0${idx + 1}`,
      action: idx % 2 === 0 ? 'BUY' : 'SELL',
      quantity: 10 * (idx + 1),
      price: 100 + idx,
    }));

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);

    // Initially, only 5 items rendered in the mobile list
    const initialListItems = screen.getAllByRole('listitem');
    expect(initialListItems.length).toBe(5);

    // "Tümünü Gör" button should be present
    const toggleButton = screen.getByRole('button', { name: 'Tümünü Gör' });
    expect(toggleButton).toBeInTheDocument();

    // Click "Tümünü Gör"
    fireEvent.click(toggleButton);

    // Expanded to all 8 trades
    const expandedListItems = screen.getAllByRole('listitem');
    expect(expandedListItems.length).toBe(8);
    expect(screen.getByRole('button', { name: 'Daralt' })).toBeInTheDocument();

    // Click "Daralt" to collapse back
    fireEvent.click(screen.getByRole('button', { name: 'Daralt' }));
    expect(screen.getAllByRole('listitem').length).toBe(5);
    expect(screen.getByRole('button', { name: 'Tümünü Gör' })).toBeInTheDocument();
  });

  it('does not render pagination button when trade count is 5 or fewer', () => {
    const mockTrades: TradeItem[] = Array.from({ length: 4 }, (_, idx) => ({
      timestamp: `2026-09-0${idx + 1}T10:00:00Z`,
      asset_code: `STK0${idx + 1}`,
      action: 'BUY',
      quantity: 10,
      price: 100,
    }));

    render(<TradeHistoryTable trades={mockTrades} isTradesLoading={false} />);
    expect(screen.queryByRole('button', { name: /Tümünü Gör|Daralt/i })).not.toBeInTheDocument();
  });
});
