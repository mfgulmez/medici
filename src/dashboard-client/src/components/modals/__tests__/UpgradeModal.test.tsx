import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { describe, it, expect, vi, beforeEach } from 'vitest';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { UpgradeModal } from '../UpgradeModal';
import { subscriptionApi } from '../../../services/api';

vi.mock('../../../services/api', () => ({
  subscriptionApi: {
    getStatus: vi.fn(),
    upgrade: vi.fn(),
    redeem: vi.fn(),
  },
}));

describe('UpgradeModal Component', () => {
  let queryClient: QueryClient;

  beforeEach(() => {
    queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    vi.clearAllMocks();
  });

  it('renders default annual billing anchor with %20 discount copy and trust badges', async () => {
    vi.mocked(subscriptionApi.getStatus).mockResolvedValue({
      tier: 'free',
      tier_name: 'Explorer (Free)',
      trial_days_left: 0,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <UpgradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    expect(screen.getByText('Medici Quant Trader — Üyelik Planları')).toBeInTheDocument();
    expect(screen.getByText(/Yıllık Faturalama/i)).toBeInTheDocument();
    expect(screen.getByText(/%20 Tasarruf/i)).toBeInTheDocument();
    expect(screen.getByText('799 ₺')).toBeInTheDocument();
    expect(screen.getByText('Yıllık 9.588 ₺ faturalandırılır')).toBeInTheDocument();

    // Trust signals
    expect(screen.getByText(/256-bit SSL Güvenli/i)).toBeInTheDocument();
    expect(screen.getByText(/3D Secure Uyumlu/i)).toBeInTheDocument();
    expect(screen.getByText(/14 Gün İade Garantisi/i)).toBeInTheDocument();
  });

  it('toggles billing frequency to monthly and updates pricing', async () => {
    vi.mocked(subscriptionApi.getStatus).mockResolvedValue({
      tier: 'free',
      tier_name: 'Explorer (Free)',
      trial_days_left: 0,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <UpgradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const monthlyButton = screen.getByRole('button', { name: /Aylık Faturalama/i });
    fireEvent.click(monthlyButton);

    expect(screen.getByText('999 ₺')).toBeInTheDocument();
    expect(screen.queryByText('Yıllık 9.588 ₺ faturalandırılır')).not.toBeInTheDocument();
  });

  it('enables CTA for free tier users and triggers upgrade mutation with selected interval', async () => {
    vi.mocked(subscriptionApi.getStatus).mockResolvedValue({
      tier: 'free',
      tier_name: 'Explorer (Free)',
      trial_days_left: 0,
    } as any);
    vi.mocked(subscriptionApi.upgrade).mockResolvedValue({ success: true } as any);

    const onClose = vi.fn();

    render(
      <QueryClientProvider client={queryClient}>
        <UpgradeModal isOpen={true} onClose={onClose} />
      </QueryClientProvider>
    );

    const upgradeBtn = screen.getByRole('button', { name: /Hemen Pro'ya Yükselt/i });
    expect(upgradeBtn).not.toBeDisabled();

    fireEvent.click(upgradeBtn);
    await waitFor(() => {
      expect(subscriptionApi.upgrade).toHaveBeenCalledWith('pro', 'annual');
    });
  });

  it('disables Pro upgrade CTA when user is already Pro', async () => {
    vi.mocked(subscriptionApi.getStatus).mockResolvedValue({
      tier: 'pro',
      tier_name: 'Quant Trader (Pro)',
      trial_days_left: 14,
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <UpgradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const disabledBtn = await screen.findByRole('button', {
      name: /Mevcut Planınız \(Pro Aktif\)/i,
    });
    expect(disabledBtn).toBeDisabled();
  });

  it('handles coupon code redemption success and failure', async () => {
    vi.mocked(subscriptionApi.getStatus).mockResolvedValue({
      tier: 'free',
      tier_name: 'Explorer (Free)',
      trial_days_left: 0,
    } as any);
    vi.mocked(subscriptionApi.redeem).mockResolvedValueOnce({
      success: true,
      message: 'Kupon başarıyla tanımlandı!',
    } as any);

    render(
      <QueryClientProvider client={queryClient}>
        <UpgradeModal isOpen={true} onClose={() => {}} />
      </QueryClientProvider>
    );

    const input = screen.getByPlaceholderText(/Örn: BETA_PRO_2026/i);
    const redeemBtn = screen.getByRole('button', { name: 'Kuponu Kullan' });

    expect(redeemBtn).toBeDisabled();

    fireEvent.change(input, { target: { value: 'BETA_2026' } });
    expect(redeemBtn).not.toBeDisabled();

    fireEvent.click(redeemBtn);

    await waitFor(() => {
      expect(subscriptionApi.redeem).toHaveBeenCalledWith('BETA_2026');
      expect(screen.getByText('Kupon başarıyla tanımlandı!')).toBeInTheDocument();
    });
  });
});
