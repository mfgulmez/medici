import React, { useState } from 'react';
import { useTranslation } from 'react-i18next';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { ShieldCheck, Lock, RefreshCw, Zap, CheckCircle2 } from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { subscriptionApi } from '../../services/api';

export interface UpgradeModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function UpgradeModal({ isOpen, onClose }: UpgradeModalProps) {
  const { t } = useTranslation(['modals', 'common']);
  const queryClient = useQueryClient();
  const [billingInterval, setBillingInterval] = useState<'annual' | 'monthly'>('annual');
  const [voucherCode, setVoucherCode] = useState('');
  const [redeemError, setRedeemError] = useState('');
  const [redeemSuccess, setRedeemSuccess] = useState('');

  const { data: statusData } = useQuery<{
    tier?: string;
    tier_name?: string;
    trial_days_left?: number;
  }>({
    queryKey: ['subscriptionStatus'],
    queryFn: async () => {
      const res: any = await subscriptionApi.getStatus();
      return res;
    },
    enabled: isOpen,
  });

  const upgradeMutation = useMutation({
    mutationFn: (interval: string) => subscriptionApi.upgrade('pro', interval),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscriptionStatus'] });
      onClose();
    },
  });

  const redeemMutation = useMutation({
    mutationFn: (code: string) => subscriptionApi.redeem(code),
    onSuccess: (data: any) => {
      setRedeemSuccess(data.message || t('upgrade.redeemSuccess', 'Kupon başarıyla uygulandı!'));
      setRedeemError('');
      setVoucherCode('');
      queryClient.invalidateQueries({ queryKey: ['subscriptionStatus'] });
    },
    onError: (err: any) => {
      setRedeemError(
        err.response?.data?.detail || t('upgrade.invalidVoucher', 'Geçersiz kupon kodu.')
      );
      setRedeemSuccess('');
    },
  });

  const isPro = statusData?.tier === 'pro' || statusData?.tier === 'admin';

  return (
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('upgrade.title', 'Medici Quant Trader — Üyelik Planları')}
      maxWidth="max-w-2xl"
    >
      <div className="space-y-6">
        {/* Current Tier Status Bar */}
        <div className="border-border-card bg-surface-card flex flex-wrap items-center justify-between gap-3 rounded-xl border p-4">
          <div>
            <p className="text-2xs text-text-muted">
              {t('upgrade.currentPlan', 'Mevcut Planınız')}
            </p>
            <h3 className="font-heading text-text-main flex items-center gap-2 text-lg font-bold">
              {statusData?.tier_name || (isPro ? 'Quant Trader (Pro)' : 'Explorer')}
              <Badge variant={isPro ? 'success' : 'neutral'} size="sm">
                {isPro
                  ? t('upgrade.proActiveBadge', 'PRO AKTİF')
                  : t('upgrade.freeBadge', 'ÜCRETSİZ')}
              </Badge>
            </h3>
          </div>
          {(statusData?.trial_days_left ?? 0) > 0 && (
            <Badge variant="warning" size="md">
              {t('upgrade.trialDaysLeft', '⏳ {{days}} gün deneme süresi kaldı', {
                days: statusData?.trial_days_left,
              })}
            </Badge>
          )}
        </div>

        {/* Annual / Monthly Toggle Anchor */}
        <div className="flex items-center justify-center">
          <div className="border-border-card bg-surface-subtle inline-flex items-center rounded-xl border p-1 shadow-inner">
            <button
              type="button"
              onClick={() => setBillingInterval('annual')}
              className={`flex min-h-[40px] cursor-pointer items-center gap-1.5 rounded-lg px-4 py-2 text-xs font-bold transition-all ${
                billingInterval === 'annual'
                  ? 'bg-primary text-white shadow-sm'
                  : 'text-text-secondary hover:text-text-main'
              }`}
            >
              <span>{t('upgrade.annualBilling', 'Yıllık Faturalama')}</span>
              <span className="bg-success/20 text-2xs text-success border-success/30 rounded border px-1.5 py-0.5 font-extrabold">
                {t('upgrade.discount20', '%20 Tasarruf')}
              </span>
            </button>
            <button
              type="button"
              onClick={() => setBillingInterval('monthly')}
              className={`min-h-[40px] cursor-pointer rounded-lg px-4 py-2 text-xs font-bold transition-all ${
                billingInterval === 'monthly'
                  ? 'bg-primary text-white shadow-sm'
                  : 'text-text-secondary hover:text-text-main'
              }`}
            >
              {t('upgrade.monthlyBilling', 'Aylık Faturalama')}
            </button>
          </div>
        </div>

        {/* Plan Cards Grid */}
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          {/* Explorer Free Plan */}
          <div className="border-border-subtle bg-surface-subtle flex flex-col justify-between rounded-xl border p-5">
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-heading text-text-main font-bold">Explorer (Free)</h4>
                <span className="text-text-main font-mono text-xl font-bold">
                  0 ₺
                  <span className="text-text-muted font-sans text-xs font-normal">
                    {t('upgrade.monthUnit', '/ay')}
                  </span>
                </span>
              </div>
              <p className="text-text-muted mb-4 text-xs">
                Temel portföy takibi ve standart teknik göstergeler.
              </p>
              <ul className="text-text-secondary space-y-2 text-xs">
                <li className="flex items-center gap-1.5">
                  <CheckCircle2 className="text-text-muted h-3.5 w-3.5 shrink-0" />
                  <span>1 Portföy (Maks 10 Varlık)</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle2 className="text-text-muted h-3.5 w-3.5 shrink-0" />
                  <span>Standart Göstergeler (SMA, RSI, MACD)</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle2 className="text-text-muted h-3.5 w-3.5 shrink-0" />
                  <span>Günlük 5 Backtest Çalıştırma</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <CheckCircle2 className="text-text-muted h-3.5 w-3.5 shrink-0" />
                  <span>2 Yıl Geçmiş Veri Testi</span>
                </li>
              </ul>
            </div>
            <div className="mt-6">
              <Button variant="secondary" className="w-full py-2.5 text-xs font-medium" disabled>
                {isPro
                  ? t('upgrade.lowerPlan', 'Daha Düşük Plan')
                  : t('upgrade.currentPlanBtn', 'Mevcut Planınız')}
              </Button>
            </div>
          </div>

          {/* Quant Trader Pro Plan */}
          <div className="border-primary/60 bg-primary-muted/15 shadow-glow-primary relative flex flex-col justify-between rounded-xl border-2 p-5">
            <span className="bg-primary text-2xs absolute -top-3 right-4 rounded-md px-2.5 py-0.5 font-bold tracking-wider text-white uppercase shadow-sm">
              {t('upgrade.recommendedBadge', 'Önerilen & Popüler')}
            </span>
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-heading text-text-main font-bold">Quant Trader (Pro)</h4>
                <div className="text-right">
                  {billingInterval === 'annual' ? (
                    <div>
                      <span className="text-text-muted mr-1.5 text-xs line-through">999 ₺</span>
                      <span className="text-primary font-mono text-2xl font-bold">799 ₺</span>
                      <span className="text-text-muted font-sans text-xs font-normal">
                        {t('upgrade.monthUnit', '/ay')}
                      </span>
                      <p className="text-2xs text-text-muted font-mono">
                        {t('upgrade.annualBilledDesc', 'Yıllık 9.588 ₺ faturalandırılır')}
                      </p>
                    </div>
                  ) : (
                    <div>
                      <span className="text-primary font-mono text-2xl font-bold">999 ₺</span>
                      <span className="text-text-muted font-sans text-xs font-normal">
                        {t('upgrade.monthUnit', '/ay')}
                      </span>
                    </div>
                  )}
                </div>
              </div>
              <p className="text-primary mb-4 text-xs font-medium">
                Bayesian optimizasyon, yapay zeka KAP analizi ve sınırsız kurumsal araçlar.
              </p>
              <ul className="text-text-secondary space-y-2 text-xs">
                <li className="flex items-center gap-1.5">
                  <Zap className="text-primary h-3.5 w-3.5 shrink-0" />
                  <span>Sınırsız Portföy & Tüm Varlık Sınıfları</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <Zap className="text-primary h-3.5 w-3.5 shrink-0" />
                  <span>KAP LLM Derin Duygu Analizi & Halka Arz Puanı</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <Zap className="text-primary h-3.5 w-3.5 shrink-0" />
                  <span>Günlük 50 Backtest & 20+ Yıllık Geçmiş</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <Zap className="text-primary h-3.5 w-3.5 shrink-0" />
                  <span>Walk-Forward & Optuna Bayesian Optimizasyon</span>
                </li>
                <li className="flex items-center gap-1.5">
                  <Zap className="text-primary h-3.5 w-3.5 shrink-0" />
                  <span>Monte Carlo Stres Testi & Otomatik IMAP Eşitleme</span>
                </li>
              </ul>
            </div>

            <div className="mt-6">
              <Button
                variant="primary"
                className="shadow-glow-primary min-h-[44px] w-full py-3 text-sm font-bold"
                disabled={isPro}
                isLoading={upgradeMutation.isPending}
                onClick={() => upgradeMutation.mutate(billingInterval)}
              >
                {isPro
                  ? t('upgrade.proActiveBtn', 'Mevcut Planınız (Pro Aktif)')
                  : t('upgrade.upgradeToPro', "Hemen Pro'ya Yükselt")}
              </Button>
            </div>
          </div>
        </div>

        {/* Trust & Security Signals */}
        <div className="border-border-card bg-surface-subtle text-2xs text-text-secondary grid grid-cols-2 gap-2 rounded-xl border p-3 sm:grid-cols-4">
          <div className="flex items-center gap-1.5">
            <Lock className="text-success h-3.5 w-3.5 shrink-0" />
            <span>{t('upgrade.sslSecure', '256-bit SSL Güvenli')}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <ShieldCheck className="text-primary h-3.5 w-3.5 shrink-0" />
            <span>{t('upgrade.secure3d', '3D Secure Uyumlu')}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <RefreshCw className="text-warning h-3.5 w-3.5 shrink-0" />
            <span>{t('upgrade.guarantee', '14 Gün İade Garantisi')}</span>
          </div>
          <div className="flex items-center gap-1.5">
            <CheckCircle2 className="text-info h-3.5 w-3.5 shrink-0" />
            <span>{t('upgrade.easyCancel', 'Tek Tıkla Kolay İptal')}</span>
          </div>
        </div>

        {/* Coupon Code Section */}
        <div className="border-border-subtle border-t pt-4">
          <label className="text-text-secondary mb-1.5 block text-xs font-semibold uppercase">
            {t('upgrade.voucherLabel', 'Promosyon / Beta Kupon Kodu')}
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder={t('upgrade.voucherPlaceholder', 'Örn: BETA_PRO_2026')}
              value={voucherCode}
              onChange={(e) => setVoucherCode(e.target.value)}
              className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary min-h-[40px] flex-1 rounded-lg border px-3 py-2 font-mono text-xs uppercase transition-colors focus:outline-none focus-visible:ring-2"
            />
            <Button
              variant="secondary"
              className="min-h-[40px] px-4 text-xs font-semibold"
              disabled={!voucherCode}
              isLoading={redeemMutation.isPending}
              onClick={() => redeemMutation.mutate(voucherCode)}
            >
              {t('upgrade.redeemBtn', 'Kuponu Kullan')}
            </Button>
          </div>
          {redeemError && <p className="text-danger mt-1.5 text-xs">{redeemError}</p>}
          {redeemSuccess && <p className="text-success mt-1.5 text-xs">{redeemSuccess}</p>}
        </div>
      </div>
    </Modal>
  );
}
