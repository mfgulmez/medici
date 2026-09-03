import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Badge } from '../ui/Badge';
import { subscriptionApi } from '../../services/api';

export interface UpgradeModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export function UpgradeModal({ isOpen, onClose }: UpgradeModalProps) {
  const queryClient = useQueryClient();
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
      setRedeemSuccess(data.message || 'Kupon başarıyla uygulandı!');
      setRedeemError('');
      setVoucherCode('');
      queryClient.invalidateQueries({ queryKey: ['subscriptionStatus'] });
    },
    onError: (err: any) => {
      setRedeemError(err.response?.data?.detail || 'Geçersiz kupon kodu.');
      setRedeemSuccess('');
    },
  });

  const isPro = statusData?.tier === 'pro' || statusData?.tier === 'admin';

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Medici Quant Trader — Üyelik Planları" maxWidth="max-w-2xl">
      <div className="space-y-6">
        <div className="flex items-center justify-between rounded-xl border border-border-card bg-surface-card p-4">
          <div>
            <p className="text-2xs text-text-muted">Mevcut Planınız</p>
            <h3 className="flex items-center gap-2 font-heading text-lg font-bold text-text-main">
              {statusData?.tier_name || 'Explorer'}
              <Badge variant={isPro ? 'success' : 'neutral'} size="sm">
                {isPro ? 'PRO AKTİF' : 'ÜCRETSİZ'}
              </Badge>
            </h3>
          </div>
          {(statusData?.trial_days_left ?? 0) > 0 && (
            <Badge variant="warning" size="md">
              ⏳ {statusData?.trial_days_left} gün deneme süresi kaldı
            </Badge>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="flex flex-col justify-between rounded-xl border border-border-subtle bg-surface-subtle p-5">
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-heading font-bold text-text-main">Explorer (Free)</h4>
                <span className="font-mono text-xl font-bold text-text-main">
                  0 ₺<span className="font-sans text-xs font-normal text-text-muted">/ay</span>
                </span>
              </div>
              <p className="mb-4 text-xs text-text-muted">
                Temel portföy takibi ve standart göstergeler.
              </p>
              <ul className="space-y-2 text-xs text-text-secondary">
                <li className="flex items-center gap-1.5">✓ 1 Portföy (Maks 10 Varlık)</li>
                <li className="flex items-center gap-1.5">
                  ✓ Standart Göstergeler (SMA, RSI, MACD, BB)
                </li>
                <li className="flex items-center gap-1.5">✓ Günlük 5 Backtest Çalıştırma</li>
                <li className="flex items-center gap-1.5">✓ 2 Yıl Geçmiş Veri Testi</li>
                <li className="flex items-center gap-1.5">✓ Manuel Ekstre Yükleme (Excel/PDF)</li>
              </ul>
            </div>
          </div>

          <div className="relative flex flex-col justify-between rounded-xl border-2 border-primary/50 bg-primary-muted/20 p-5 shadow-glow-primary">
            <span className="absolute -top-3 right-4 rounded-md bg-primary px-2 py-0.5 text-2xs font-bold tracking-wider text-white uppercase shadow-sm">
              En Popüler
            </span>
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-heading font-bold text-text-main">Quant Trader (Pro)</h4>
                <span className="font-mono text-xl font-bold text-text-main">
                  999 ₺<span className="font-sans text-xs font-normal text-text-muted">/ay</span>
                </span>
              </div>
              <p className="mb-4 text-xs text-primary font-medium">
                Bayesian optimizasyon ve yapay zeka KAP analizleri.
              </p>
              <ul className="space-y-2 text-xs text-text-secondary">
                <li className="flex items-center gap-1.5">✨ 5 Portföy & Sınırsız Varlık</li>
                <li className="flex items-center gap-1.5">
                  ✨ KAP LLM Derin Duygu Analizi & Halka Arz Puanı
                </li>
                <li className="flex items-center gap-1.5">
                  ✨ Günlük 50 Backtest & 20+ Yıllık Geçmiş
                </li>
                <li className="flex items-center gap-1.5">
                  ✨ Walk-Forward & Bayesian (Optuna) Optimizasyon
                </li>
                <li className="flex items-center gap-1.5">
                  ✨ Monte Carlo Stres Testi & CSV Dışa Aktarım
                </li>
                <li className="flex items-center gap-1.5">✨ Otomatik E-Posta IMAP Eşitleme</li>
              </ul>
            </div>

            <Button
              variant="primary"
              className="mt-5 w-full py-2 text-xs font-bold"
              disabled={isPro}
              isLoading={upgradeMutation.isPending}
              onClick={() => upgradeMutation.mutate('monthly')}
            >
              {isPro ? 'Mevcut Planınız' : 'Pro Planına Yükselt (Simüle)'}
            </Button>
          </div>
        </div>

        <div className="border-t border-border-subtle pt-4">
          <label className="mb-1.5 block text-xs font-semibold text-text-secondary uppercase">
            Promosyon / Beta Kupon Kodu
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Örn: BETA_PRO_2026"
              value={voucherCode}
              onChange={(e) => setVoucherCode(e.target.value)}
              className="flex-1 rounded-lg border border-border-card bg-surface-input px-3 py-1.5 font-mono text-xs text-text-main uppercase transition-colors focus:border-border-focus focus:outline-none focus-visible:ring-2 focus-visible:ring-primary"
            />
            <Button
              variant="secondary"
              className="px-4 text-xs"
              disabled={!voucherCode}
              isLoading={redeemMutation.isPending}
              onClick={() => redeemMutation.mutate(voucherCode)}
            >
              Kuponu Kullan
            </Button>
          </div>
          {redeemError && <p className="mt-1.5 text-xs text-danger">{redeemError}</p>}
          {redeemSuccess && <p className="mt-1.5 text-xs text-success">{redeemSuccess}</p>}
        </div>
      </div>
    </Modal>
  );
}
