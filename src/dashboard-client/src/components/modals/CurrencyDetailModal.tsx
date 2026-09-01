import React, { useMemo } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import {
  DollarSign,
  Euro,
  Coins,
  ArrowRightLeft,
  Sparkles,
  ShieldCheck,
  Scale,
} from 'lucide-react';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { useMarketOverview, useMarketHistorical } from '../../hooks/useDashboardData';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';

const conversionSchema = z.object({
  amount: z
    .string()
    .min(1, 'Tutar giriniz')
    .refine(
      (val) => !isNaN(parseFloat(val)) && parseFloat(val) > 0,
      'Geçerli bir pozitif tutar giriniz'
    ),
  direction: z.enum(['CURRENCY_TO_TRY', 'TRY_TO_CURRENCY']),
});

const CURRENCY_INFO: Record<string, any> = {
  USD: {
    name: 'Amerikan Doları',
    symbol: '$',
    unit: 'TRY',
    badge: 'USD/TRY',
    icon: DollarSign,
    color: '#3B82F6',
    description: 'ABD Doları / Türk Lirası TCMB Gösterge Kuru',
  },
  'USD/TRY': {
    name: 'Amerikan Doları',
    symbol: '$',
    unit: 'TRY',
    badge: 'USD/TRY',
    icon: DollarSign,
    color: '#3B82F6',
    description: 'ABD Doları / Türk Lirası TCMB Gösterge Kuru',
  },
  EUR: {
    name: 'Euro',
    symbol: '€',
    unit: 'TRY',
    badge: 'EUR/TRY',
    icon: Euro,
    color: '#10B981',
    description: 'Euro / Türk Lirası TCMB Gösterge Kuru',
  },
  'EUR/TRY': {
    name: 'Euro',
    symbol: '€',
    unit: 'TRY',
    badge: 'EUR/TRY',
    icon: Euro,
    color: '#10B981',
    description: 'Euro / Türk Lirası TCMB Gösterge Kuru',
  },
  GBP: {
    name: 'İngiliz Sterlini',
    symbol: '£',
    unit: 'TRY',
    badge: 'GBP/TRY',
    icon: Coins,
    color: '#8B5CF6',
    description: 'İngiliz Sterlini / Türk Lirası TCMB Kuru',
  },
  'GBP/TRY': {
    name: 'İngiliz Sterlini',
    symbol: '£',
    unit: 'TRY',
    badge: 'GBP/TRY',
    icon: Coins,
    color: '#8B5CF6',
    description: 'İngiliz Sterlini / Türk Lirası TCMB Kuru',
  },
  GOLD: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    color: '#F59E0B',
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  GLD: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    color: '#F59E0B',
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  XAU: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    color: '#F59E0B',
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  CHF: {
    name: 'İsviçre Frangı',
    symbol: 'CHF',
    unit: 'TRY',
    badge: 'CHF/TRY',
    icon: Coins,
    color: '#EC4899',
    description: 'İsviçre Frangı / Türk Lirası TCMB Kuru',
  },
  JPY: {
    name: 'Japon Yeni',
    symbol: '¥',
    unit: 'TRY',
    badge: 'JPY/TRY',
    icon: Coins,
    color: '#EF4444',
    description: 'Japon Yeni / Türk Lirası TCMB Kuru',
  },
};

export interface CurrencyDetailModalProps {
  isOpen: boolean;
  onClose: () => void;
  currencyCode?: any;
  onTrade?: (code: string, action: 'BUY' | 'SELL', price: any) => void;
}

export function CurrencyDetailModal({
  isOpen,
  onClose,
  currencyCode,
  onTrade,
}: CurrencyDetailModalProps) {
  const { timeframe, setTimeframe, selectedTf, startDate } = useTimeframe('1M');

  const rawCode =
    typeof currencyCode === 'object' && currencyCode !== null
      ? currencyCode.code
      : currencyCode || '';
  const codeUpper = rawCode.toUpperCase().trim();

  const info = CURRENCY_INFO[codeUpper] || {
    name: `${codeUpper} Döviz Kuru`,
    symbol: codeUpper,
    unit: 'TRY',
    badge: `${codeUpper}/TRY`,
    icon: Coins,
    color: '#3B82F6',
    description: `${codeUpper} Türk Lirası Piyasa Kuru`,
  };

  const CurrencyIcon = info.icon;

  const { data: marketData, isLoading: isMarketLoading } = useMarketOverview();

  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen && codeUpper ? codeUpper : null,
    startDate
  );

  const livePrice = useMemo(() => {
    if (!marketData) return 0;
    if (codeUpper === 'GOLD' || codeUpper === 'GLD' || codeUpper === 'XAU') {
      return parseFloat(String(marketData.gold || 0));
    }
    const currDict = marketData.currencies || {};
    if (currDict[codeUpper]) return parseFloat(String(currDict[codeUpper]));
    if (currDict[`${codeUpper}/TRY`]) return parseFloat(String(currDict[`${codeUpper}/TRY`]));
    const foundKey = Object.keys(currDict).find(
      (k) => k.toUpperCase() === codeUpper || k.toUpperCase().startsWith(codeUpper)
    );
    if (foundKey) return parseFloat(String(currDict[foundKey]));
    return 0;
  }, [marketData, codeUpper]);

  const { normalizedHistory, stats } = usePriceHistoryStats(historyData, livePrice, startDate);

  const currentPrice =
    livePrice > 0
      ? livePrice
      : normalizedHistory.length
        ? parseFloat(String(normalizedHistory[normalizedHistory.length - 1].price))
        : 0;

  const { register, handleSubmit, watch, setValue } = useForm({
    resolver: zodResolver(conversionSchema),
    defaultValues: {
      amount: '100',
      direction: 'CURRENCY_TO_TRY' as const,
    },
  });

  const watchAmount = watch('amount');
  const watchDirection = watch('direction');

  const calculatedResult = useMemo(() => {
    const num = parseFloat(watchAmount);
    if (isNaN(num) || num <= 0 || !currentPrice) return null;
    if (watchDirection === 'CURRENCY_TO_TRY') {
      const val = num * currentPrice;
      const formattedVal = val.toLocaleString('tr-TR', {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      });
      return {
        value: val,
        unit: 'TRY',
        formatted: `${formattedVal} TRY`,
        label: `${num.toLocaleString('tr-TR')} ${info.symbol} = ${formattedVal} TRY`,
      };
    } else {
      const val = num / currentPrice;
      const formattedVal = val.toLocaleString('tr-TR', {
        minimumFractionDigits: 4,
        maximumFractionDigits: 4,
      });
      return {
        value: val,
        unit: info.symbol,
        formatted: `${formattedVal} ${info.symbol}`,
        label: `${num.toLocaleString('tr-TR')} TRY = ${formattedVal} ${info.symbol}`,
      };
    }
  }, [watchAmount, watchDirection, currentPrice, info.symbol]);

  const toggleDirection = () => {
    setValue(
      'direction',
      watchDirection === 'CURRENCY_TO_TRY' ? 'TRY_TO_CURRENCY' : 'CURRENCY_TO_TRY'
    );
  };

  if (!codeUpper) return null;

  return (
    <Modal isOpen={isOpen} onClose={onClose} title="Döviz / Kur Detayı" maxWidth="max-w-xl">
      {isMarketLoading ? (
        <div className="space-y-3 py-4" aria-busy="true">
          <Skeleton variant="card" height="100px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : (
        <div className="space-y-2.5">
          <div
            className="relative overflow-hidden rounded-xl border bg-gradient-to-br from-white/[0.05] to-white/[0.02] p-3.5 transition-all duration-300"
            style={{ borderColor: 'rgba(255,255,255,0.08)' }}
          >
            <div
              className="absolute top-0 left-0 h-[3px] w-full"
              style={{ backgroundColor: info.color }}
            />

            <div className="flex items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-2.5">
                <div
                  className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl shadow-inner"
                  style={{
                    backgroundColor: `${info.color}20`,
                    color: info.color,
                    border: `1px solid ${info.color}40`,
                  }}
                >
                  <CurrencyIcon className="h-4.5 w-4.5" />
                </div>
                <div className="min-w-0">
                  <h3 className="text-text-main flex items-center gap-2 text-base leading-tight font-bold tracking-tight">
                    {info.name}
                  </h3>
                  <p
                    className="text-text-muted mt-0.5 truncate text-[11px]"
                    title={info.description}
                  >
                    {info.description}
                  </p>
                </div>
              </div>

              <span className="shrink-0 rounded-md border border-white/15 bg-white/10 px-2 py-0.5 text-[10px] font-bold tracking-wider text-white uppercase">
                {info.badge}
              </span>
            </div>

            <div className="mt-2.5 grid grid-cols-12 items-center gap-2 border-t border-white/10 pt-2">
              <div className="col-span-6 sm:col-span-5">
                <div className="text-text-muted text-[9px] font-medium tracking-wider uppercase">
                  Anlık Gösterge Fiyatı
                </div>
                <div className="text-text-main mt-0.5 flex items-center gap-1.5 font-mono text-base font-bold tracking-tight">
                  <span>
                    {currentPrice > 0
                      ? currentPrice.toLocaleString('tr-TR', {
                          minimumFractionDigits: 4,
                          maximumFractionDigits: 4,
                        })
                      : '---'}
                  </span>
                  {stats.changePct !== 0 && (
                    <span
                      className={`rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${
                        stats.changePct >= 0
                          ? 'bg-success/15 text-success'
                          : 'bg-danger/15 text-danger'
                      }`}
                    >
                      {stats.changePct >= 0 ? '+' : ''}
                      {stats.changePct.toFixed(2)}%
                    </span>
                  )}
                </div>
              </div>

              <div className="col-span-6 grid grid-cols-3 gap-1 rounded-lg border border-white/5 bg-black/20 p-1.5 text-center sm:col-span-7">
                <div>
                  <div className="text-text-muted text-[8px] tracking-wider uppercase">
                    {selectedTf.label} Düşük
                  </div>
                  <div className="text-text-main font-mono text-[11px] font-bold">
                    {stats.min > 0 ? stats.min.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-text-muted text-[8px] tracking-wider uppercase">
                    {selectedTf.label} Ort.
                  </div>
                  <div className="text-text-main font-mono text-[11px] font-bold">
                    {stats.avg > 0 ? stats.avg.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-text-muted text-[8px] tracking-wider uppercase">
                    {selectedTf.label} Yüksek
                  </div>
                  <div className="text-text-main font-mono text-[11px] font-bold">
                    {stats.max > 0 ? stats.max.toFixed(4) : '—'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="rounded-xl border border-[rgba(255,255,255,0.05)] bg-[rgba(255,255,255,0.03)] p-3">
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-text-secondary flex items-center gap-1.5 text-xs font-bold tracking-wider uppercase">
                <Scale className="text-primary h-3.5 w-3.5" /> Hızlı Dönüştürücü
              </h4>
              <button
                type="button"
                onClick={toggleDirection}
                className="text-primary flex items-center gap-1 text-[11px] font-medium transition-colors hover:underline"
              >
                <ArrowRightLeft className="h-3 w-3" /> Yönü Değiştir
              </button>
            </div>

            <form
              onSubmit={handleSubmit(() => {})}
              className="grid grid-cols-1 items-center gap-2 sm:grid-cols-2"
            >
              <div className="relative">
                <input
                  id="currency-amount-input"
                  type="number"
                  step="any"
                  {...register('amount')}
                  className="focus:border-primary w-full rounded-lg border border-white/10 bg-black/30 px-3 py-1 pr-14 font-mono text-xs text-white transition-colors focus:outline-none"
                  placeholder="Tutar..."
                />
                <span className="text-text-secondary absolute top-1 right-2.5 text-[11px] font-bold">
                  {watchDirection === 'CURRENCY_TO_TRY' ? info.symbol : 'TRY'}
                </span>
              </div>

              <div className="flex h-[32px] min-w-0 items-center justify-between rounded-lg border border-white/10 bg-black/30 px-3 py-1.5">
                <span className="text-text-muted shrink-0 text-[10px] font-medium uppercase">
                  Karşılığı:
                </span>
                <span className="text-success ml-2 truncate font-mono text-xs font-bold">
                  {calculatedResult ? calculatedResult.formatted : '—'}
                </span>
              </div>
            </form>
          </div>

          <PriceHistoryChart
            timeframe={timeframe}
            setTimeframe={setTimeframe}
            selectedTf={selectedTf}
            isHistoryLoading={isHistoryLoading}
            normalizedHistory={normalizedHistory}
            dataLabel="Kur"
            colorVar="--color-primary"
            fallbackColor={info.color || '#3B82F6'}
          />

          <Button
            variant="primary"
            className="flex w-full items-center justify-center gap-2 py-2.5 font-bold tracking-wide"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(codeUpper, 'BUY', currentPrice);
            }}
          >
            <ShieldCheck className="h-4 w-4" /> Hızlı Alım / Satım Yap
          </Button>
        </div>
      )}
    </Modal>
  );
}
