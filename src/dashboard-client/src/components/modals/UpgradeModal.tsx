import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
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
    <Modal isOpen={isOpen} onClose={onClose} title="Medici Quant Trader — Üyelik Planları">
      <div className="max-w-2xl space-y-6">
        <div className="flex items-center justify-between rounded-lg border border-[rgba(255,255,255,0.08)] bg-[rgba(255,255,255,0.03)] p-4">
          <div>
            <p className="text-text-muted text-xs">Mevcut Planınız</p>
            <h3 className="flex items-center gap-2 text-lg font-bold text-white">
              {statusData?.tier_name || 'Explorer'}
              <span
                className={`rounded px-2 py-0.5 text-xs font-bold ${isPro ? 'bg-success/20 text-success' : 'bg-white/10 text-gray-300'}`}
              >
                {isPro ? 'PRO AKTİF' : 'ÜCRETSİZ'}
              </span>
            </h3>
          </div>
          {(statusData?.trial_days_left ?? 0) > 0 && (
            <div className="text-right">
              <span className="bg-primary/20 text-primary rounded-full px-2.5 py-1 text-xs font-semibold">
                ⏳ {statusData?.trial_days_left} gün deneme süresi kaldı
              </span>
            </div>
          )}
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="flex flex-col justify-between rounded-lg border border-white/10 bg-black/30 p-5">
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-bold text-white">Explorer (Free)</h4>
                <span className="text-xl font-bold text-white">
                  0 ₺<span className="text-xs font-normal text-gray-400">/ay</span>
                </span>
              </div>
              <p className="text-text-muted mb-4 text-xs">
                Temel portföy takibi ve standart göstergeler.
              </p>
              <ul className="space-y-2 text-xs text-gray-300">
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

          <div className="border-primary/40 from-primary/10 relative flex flex-col justify-between rounded-lg border-2 bg-gradient-to-b to-black/40 p-5 shadow-lg">
            <span className="bg-primary absolute -top-3 right-4 rounded px-2 py-0.5 text-[10px] font-bold tracking-wider text-white uppercase shadow">
              En Popüler
            </span>
            <div>
              <div className="mb-2 flex items-baseline justify-between">
                <h4 className="font-bold text-white">Quant Trader (Pro)</h4>
                <span className="text-xl font-bold text-white">
                  999 ₺<span className="text-xs font-normal text-gray-400">/ay</span>
                </span>
              </div>
              <p className="text-primary/90 mb-4 text-xs">
                Bayesian optimizasyon ve yapay zeka KAP analizleri.
              </p>
              <ul className="space-y-2 text-xs text-gray-200">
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
              disabled={isPro || upgradeMutation.isPending}
              onClick={() => upgradeMutation.mutate('monthly')}
            >
              {isPro
                ? 'Mevcut Planınız'
                : upgradeMutation.isPending
                  ? 'Aktifleştiriliyor...'
                  : 'Pro Planına Yükselt (Simüle)'}
            </Button>
          </div>
        </div>

        <div className="border-t border-white/10 pt-4">
          <label className="text-text-secondary mb-1.5 block text-xs font-semibold">
            Promosyon / Beta Kupon Kodu
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Örn: BETA_PRO_2026"
              value={voucherCode}
              onChange={(e) => setVoucherCode(e.target.value)}
              className="focus:border-primary flex-1 rounded border border-white/10 bg-black/40 px-3 py-1.5 text-xs text-white uppercase focus:outline-none"
            />
            <Button
              variant="secondary"
              className="px-4 text-xs"
              disabled={!voucherCode || redeemMutation.isPending}
              onClick={() => redeemMutation.mutate(voucherCode)}
            >
              {redeemMutation.isPending ? 'Uygulanıyor...' : 'Kuponu Kullan'}
            </Button>
          </div>
          {redeemError && <p className="mt-1.5 text-xs text-red-400">{redeemError}</p>}
          {redeemSuccess && <p className="mt-1.5 text-xs text-green-400">{redeemSuccess}</p>}
        </div>
      </div>
    </Modal>
  );
}
