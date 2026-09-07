import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { TradeModal } from '../TradeModal';
import api from '../../../services/api';
import { toast } from 'sonner';

vi.mock('../../../services/api', () => ({
  default: {
    post: vi.fn(),
  },
}));

vi.mock('sonner', () => ({
  toast: {
    success: vi.fn(),
    error: vi.fn(),
  },
}));

describe('TradeModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
  });

  it('renders modal structure with default buy state and empty fields', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Hızlı İşlem (Emir İletimi)')).toBeInTheDocument();
    expect(screen.getByLabelText(/Varlık \(Hisse \/ Fon Kodu\)/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Alış Emri' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Satış Emri' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Alış Emrini İlet' })).toBeInTheDocument();
  });

  it('pre-fills form inputs from initialData prop', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal
          isOpen={true}
          onClose={() => {}}
          initialData={{
            asset: 'THYAO',
            action: 'BUY',
            price: 310.5,
            amount: 15000,
          }}
        />
      </QueryClientProvider>
    );

    const assetInput = screen.getByLabelText(/Varlık \(Hisse \/ Fon Kodu\)/i) as HTMLInputElement;
    const priceInput = screen.getByLabelText(/Birim Fiyat/i) as HTMLInputElement;
    const amountInput = screen.getByLabelText(/Toplam Tutar/i) as HTMLInputElement;

    expect(assetInput.value).toBe('THYAO');
    expect(priceInput.value).toBe('310.5');
    expect(amountInput.value).toBe('15000');
  });

  it('switches between amount and quantity modes with dynamic estimation', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal
          isOpen={true}
          onClose={() => {}}
          initialData={{
            asset: 'BIMAS',
            action: 'BUY',
            price: 500,
            amount: 5000,
          }}
        />
      </QueryClientProvider>
    );

    // Initial AMOUNT mode estimation
    expect(screen.getByText(/Tahmini Adet: ~10.00/i)).toBeInTheDocument();

    // Switch to QUANTITY mode
    const qtyModeBtn = screen.getByRole('button', { name: 'Adet ile İşlem (Lot)' });
    fireEvent.click(qtyModeBtn);

    const qtyInput = screen.getByLabelText(/İşlem Adedi \(Lot\)/i);
    fireEvent.change(qtyInput, { target: { value: '25' } });

    expect(screen.getByText(/Tahmini Tutar: ~₺12.500,00/i)).toBeInTheDocument();
  });

  it('validates required fields on submit', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const submitBtn = screen.getByRole('button', { name: 'Alış Emrini İlet' });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Varlık kodu girilmelidir/i)).toBeInTheDocument();
      expect(screen.getByText(/Fiyat sıfırdan büyük olmalıdır/i)).toBeInTheDocument();
    });
    expect(api.post).not.toHaveBeenCalled();
  });

  it('submits a valid trade and invalidates portfolio queries', async () => {
    vi.mocked(api.post).mockResolvedValueOnce({ data: { success: true } });
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal
          isOpen={true}
          onClose={onClose}
          initialData={{
            asset: 'EREGL',
            action: 'BUY',
            price: 50,
            amount: 1000,
          }}
        />
      </QueryClientProvider>
    );

    const submitBtn = screen.getByRole('button', { name: 'Alış Emrini İlet' });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(api.post).toHaveBeenCalledWith('/trades', {
        asset_code: 'EREGL',
        asset_type: 'EQUITY',
        action: 'BUY',
        quantity: 20, // 1000 / 50 = 20
        price: 50,
        notes: 'Manual web trade (AMOUNT)',
      });
      expect(toast.success).toHaveBeenCalledWith(
        expect.stringContaining('EREGL için Alış emri iletildi')
      );
      expect(onClose).toHaveBeenCalled();
    });
  });

  it('handles order placement rejection gracefully', async () => {
    vi.mocked(api.post).mockRejectedValueOnce(new Error('Piyasa kapalı'));
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <QueryClientProvider client={queryClient}>
        <TradeModal
          isOpen={true}
          onClose={() => {}}
          initialData={{
            asset: 'KCHOL',
            action: 'SELL',
            price: 200,
            amount: 2000,
          }}
        />
      </QueryClientProvider>
    );

    fireEvent.click(screen.getByRole('button', { name: 'Satış Emrini İlet' }));

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith(expect.stringContaining('Emir iletimi başarısız'));
    });
    consoleSpy.mockRestore();
  });
});
