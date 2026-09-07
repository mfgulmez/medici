import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { BalanceModal } from '../BalanceModal';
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

vi.mock('../../../hooks/useDashboardData', () => ({
  usePortfolio: () => ({
    data: {
      cash_balance: '10000.00',
    },
  }),
}));

describe('BalanceModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
  });

  it('renders modal structure with default deposit state', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Nakit Bakiye İşlemi')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Para Yatırma' })).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Para Çekme' })).toBeInTheDocument();
    expect(screen.getByLabelText(/Tutar \(TRY\)/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/İşlem Tarihi/i)).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Bakiyeyi Artır' })).toBeInTheDocument();
  });

  it('toggles between deposit and withdrawal modes', () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const withdrawBtn = screen.getByRole('button', { name: 'Para Çekme' });
    fireEvent.click(withdrawBtn);

    expect(screen.getByRole('button', { name: 'Bakiyeyi Azalt' })).toBeInTheDocument();

    const depositBtn = screen.getByRole('button', { name: 'Para Yatırma' });
    fireEvent.click(depositBtn);

    expect(screen.getByRole('button', { name: 'Bakiyeyi Artır' })).toBeInTheDocument();
  });

  it('validates required positive amount on submit', async () => {
    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const submitBtn = screen.getByRole('button', { name: 'Bakiyeyi Artır' });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      expect(screen.getByText(/Tutar sıfırdan büyük olmalıdır/i)).toBeInTheDocument();
    });
    expect(api.post).not.toHaveBeenCalled();
  });

  it('submits deposit successfully and updates portfolio balance', async () => {
    vi.mocked(api.post).mockResolvedValueOnce({ data: { success: true } });
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={onClose} />
      </QueryClientProvider>
    );

    const amountInput = screen.getByLabelText(/Tutar \(TRY\)/i);
    fireEvent.change(amountInput, { target: { value: '2500' } });

    const submitBtn = screen.getByRole('button', { name: 'Bakiyeyi Artır' });
    fireEvent.click(submitBtn);

    await waitFor(() => {
      // Current cash is 10000 + 2500 deposit = 12500
      expect(api.post).toHaveBeenCalledWith('/balance', { amount: 12500 });
      expect(toast.success).toHaveBeenCalledWith(expect.stringContaining('2.500 hesaba yatırıldı'));
      expect(onClose).toHaveBeenCalled();
    });
  });

  it('submits withdrawal successfully with correct balance subtraction', async () => {
    vi.mocked(api.post).mockResolvedValueOnce({ data: { success: true } });
    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={onClose} />
      </QueryClientProvider>
    );

    // Switch to withdrawal
    fireEvent.click(screen.getByRole('button', { name: 'Para Çekme' }));

    const amountInput = screen.getByLabelText(/Tutar \(TRY\)/i);
    fireEvent.change(amountInput, { target: { value: '4000' } });

    fireEvent.click(screen.getByRole('button', { name: 'Bakiyeyi Azalt' }));

    await waitFor(() => {
      // Current cash is 10000 - 4000 = 6000
      expect(api.post).toHaveBeenCalledWith('/balance', { amount: 6000 });
      expect(toast.success).toHaveBeenCalledWith(expect.stringContaining('4.000 hesaptan çekildi'));
      expect(onClose).toHaveBeenCalled();
    });
  });

  it('handles submission error gracefully and displays toast error', async () => {
    vi.mocked(api.post).mockRejectedValueOnce(new Error('Yetersiz bakiye'));
    const consoleSpy = vi.spyOn(console, 'error').mockImplementation(() => {});

    render(
      <QueryClientProvider client={queryClient}>
        <BalanceModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const amountInput = screen.getByLabelText(/Tutar \(TRY\)/i);
    fireEvent.change(amountInput, { target: { value: '1000' } });

    fireEvent.click(screen.getByRole('button', { name: 'Bakiyeyi Artır' }));

    await waitFor(() => {
      expect(toast.error).toHaveBeenCalledWith(expect.stringContaining('Bakiye işlemi başarısız'));
    });
    consoleSpy.mockRestore();
  });
});
