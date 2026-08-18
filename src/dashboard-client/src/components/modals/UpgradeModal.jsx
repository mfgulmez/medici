import React, { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { subscriptionApi } from '../../services/api';

export function UpgradeModal({ isOpen, onClose }) {
  const queryClient = useQueryClient();
  const [voucherCode, setVoucherCode] = useState('');
  const [redeemError, setRedeemError] = useState('');
  const [redeemSuccess, setRedeemSuccess] = useState('');

  const { data: statusData, isLoading: isStatusLoading } = useQuery({
    queryKey: ['subscriptionStatus'],
    queryFn: subscriptionApi.getStatus,
    enabled: isOpen,
  });

  const upgradeMutation = useMutation({
    mutationFn: (interval) => subscriptionApi.upgrade('pro', interval),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['subscriptionStatus'] });
      onClose();
    },
  });

  const redeemMutation = useMutation({
    mutationFn: (code) => subscriptionApi.redeem(code),
    onSuccess: (data) => {
      setRedeemSuccess(data.message || 'Kupon başarıyla uygulandı!');
      setRedeemError('');
      setVoucherCode('');
      queryClient.invalidateQueries({ queryKey: ['subscriptionStatus'] });
    },
    onError: (err) => {
      setRedeemError(err.response?.data?.detail || 'Geçersiz kupon kodu.');
      setRedeemSuccess('');
    },
  });

  const isPro = statusData?.tier === 'pro' || statusData?.tier === 'admin';

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Medici Quant Trader — Üyelik Planları">
      <div className="space-y-6 max-w-2xl">
        {/* Active Tier Summary Header */}
        <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.08)] rounded-lg p-4 flex justify-between items-center">
          <div>
            <p className="text-xs text-[var(--color-text-muted)]">Mevcut Planınız</p>
            <h3 className="font-bold text-lg text-white flex items-center gap-2">
              {statusData?.tier_name || 'Explorer'}
              <span className={`px-2 py-0.5 rounded text-xs font-bold ${isPro ? 'bg-[var(--color-success)]/20 text-[var(--color-success)]' : 'bg-white/10 text-gray-300'}`}>
                {isPro ? 'PRO AKTİF' : 'ÜCRETSİZ'}
              </span>
            </h3>
          </div>
          {statusData?.trial_days_left > 0 && (
            <div className="text-right">
              <span className="text-xs bg-[var(--color-primary)]/20 text-[var(--color-primary)] px-2.5 py-1 rounded-full font-semibold">
                ⏳ {statusData.trial_days_left} gün deneme süresi kaldı
              </span>
            </div>
          )}
        </div>

        {/* Pricing & Feature Cards */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Free Tier Card */}
          <div className="bg-black/30 border border-white/10 rounded-lg p-5 flex flex-col justify-between">
            <div>
              <div className="flex justify-between items-baseline mb-2">
                <h4 className="font-bold text-white">Explorer (Free)</h4>
                <span className="text-xl font-bold text-white">0 ₺<span className="text-xs font-normal text-gray-400">/ay</span></span>
              </div>
              <p className="text-xs text-[var(--color-text-muted)] mb-4">Temel portföy takibi ve standart göstergeler.</p>
              <ul className="text-xs space-y-2 text-gray-300">
                <li className="flex items-center gap-1.5">✓ 1 Portföy (Maks 10 Varlık)</li>
                <li className="flex items-center gap-1.5">✓ Standart Göstergeler (SMA, RSI, MACD, BB)</li>
                <li className="flex items-center gap-1.5">✓ Günlük 5 Backtest Çalıştırma</li>
                <li className="flex items-center gap-1.5">✓ 2 Yıl Geçmiş Veri Testi</li>
                <li className="flex items-center gap-1.5">✓ Manuel Ekstre Yükleme (Excel/PDF)</li>
              </ul>
            </div>
          </div>

          {/* Pro Tier Card */}
          <div className="bg-gradient-to-b from-[var(--color-primary)]/10 to-black/40 border-2 border-[var(--color-primary)]/40 rounded-lg p-5 flex flex-col justify-between relative shadow-lg">
            <span className="absolute -top-3 right-4 bg-[var(--color-primary)] text-white text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded shadow">
              En Popüler
            </span>
            <div>
              <div className="flex justify-between items-baseline mb-2">
                <h4 className="font-bold text-white">Quant Trader (Pro)</h4>
                <span className="text-xl font-bold text-white">999 ₺<span className="text-xs font-normal text-gray-400">/ay</span></span>
              </div>
              <p className="text-xs text-[var(--color-primary)]/90 mb-4">Bayesian optimizasyon ve yapay zeka KAP analizleri.</p>
              <ul className="text-xs space-y-2 text-gray-200">
                <li className="flex items-center gap-1.5">✨ 5 Portföy & Sınırsız Varlık</li>
                <li className="flex items-center gap-1.5">✨ KAP LLM Derin Duygu Analizi & Halka Arz Puanı</li>
                <li className="flex items-center gap-1.5">✨ Günlük 50 Backtest & 20+ Yıllık Geçmiş</li>
                <li className="flex items-center gap-1.5">✨ Walk-Forward & Bayesian (Optuna) Optimizasyon</li>
                <li className="flex items-center gap-1.5">✨ Monte Carlo Stres Testi & CSV Dışa Aktarım</li>
                <li className="flex items-center gap-1.5">✨ Otomatik E-Posta IMAP Eşitleme</li>
              </ul>
            </div>

            <Button
              variant="primary"
              className="w-full mt-5 text-xs py-2 font-bold"
              disabled={isPro || upgradeMutation.isPending}
              onClick={() => upgradeMutation.mutate('monthly')}
            >
              {isPro ? 'Mevcut Planınız' : upgradeMutation.isPending ? 'Aktifleştiriliyor...' : 'Pro Planına Yükselt (Simüle)'}
            </Button>
          </div>
        </div>

        {/* Promo Voucher Redemption Form */}
        <div className="border-t border-white/10 pt-4">
          <label className="block text-xs font-semibold text-[var(--color-text-secondary)] mb-1.5">
            Promosyon / Beta Kupon Kodu
          </label>
          <div className="flex gap-2">
            <input
              type="text"
              placeholder="Örn: BETA_PRO_2026"
              value={voucherCode}
              onChange={(e) => setVoucherCode(e.target.value)}
              className="flex-1 bg-black/40 border border-white/10 rounded px-3 py-1.5 text-xs text-white uppercase focus:outline-none focus:border-[var(--color-primary)]"
            />
            <Button
              variant="secondary"
              className="text-xs px-4"
              disabled={!voucherCode || redeemMutation.isPending}
              onClick={() => redeemMutation.mutate(voucherCode)}
            >
              {redeemMutation.isPending ? 'Uygulanıyor...' : 'Kuponu Kullan'}
            </Button>
          </div>
          {redeemError && <p className="text-xs text-red-400 mt-1.5">{redeemError}</p>}
          {redeemSuccess && <p className="text-xs text-green-400 mt-1.5">{redeemSuccess}</p>}
        </div>
      </div>
    </Modal>
  );
}
