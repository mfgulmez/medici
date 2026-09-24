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
import { Badge } from '../ui/Badge';
import { useMarketOverview, useMarketHistorical } from '../../hooks/useDashboardData';
import { useTimeframe, usePriceHistoryStats } from '../../hooks/usePriceHistoryStats';
import { PriceHistoryChart } from '../dashboard/PriceHistoryChart';
import { useTranslation } from 'react-i18next';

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
    badgeVariant: 'primary' as const,
    description: 'ABD Doları / Türk Lirası TCMB Gösterge Kuru',
  },
  'USD/TRY': {
    name: 'Amerikan Doları',
    symbol: '$',
    unit: 'TRY',
    badge: 'USD/TRY',
    icon: DollarSign,
    badgeVariant: 'primary' as const,
    description: 'ABD Doları / Türk Lirası TCMB Gösterge Kuru',
  },
  EUR: {
    name: 'Euro',
    symbol: '€',
    unit: 'TRY',
    badge: 'EUR/TRY',
    icon: Euro,
    badgeVariant: 'success' as const,
    description: 'Euro / Türk Lirası TCMB Gösterge Kuru',
  },
  'EUR/TRY': {
    name: 'Euro',
    symbol: '€',
    unit: 'TRY',
    badge: 'EUR/TRY',
    icon: Euro,
    badgeVariant: 'success' as const,
    description: 'Euro / Türk Lirası TCMB Gösterge Kuru',
  },
  GBP: {
    name: 'İngiliz Sterlini',
    symbol: '£',
    unit: 'TRY',
    badge: 'GBP/TRY',
    icon: Coins,
    badgeVariant: 'purple' as const,
    description: 'İngiliz Sterlini / Türk Lirası TCMB Kuru',
  },
  'GBP/TRY': {
    name: 'İngiliz Sterlini',
    symbol: '£',
    unit: 'TRY',
    badge: 'GBP/TRY',
    icon: Coins,
    badgeVariant: 'purple' as const,
    description: 'İngiliz Sterlini / Türk Lirası TCMB Kuru',
  },
  GOLD: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    badgeVariant: 'warning' as const,
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  GLD: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    badgeVariant: 'warning' as const,
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  XAU: {
    name: 'Gram Altın',
    symbol: 'g',
    unit: 'TRY/g',
    badge: 'XAU/TRY',
    icon: Sparkles,
    badgeVariant: 'warning' as const,
    description: 'Gram Altın / Türk Lirası Piyasa Kuru',
  },
  CHF: {
    name: 'İsviçre Frangı',
    symbol: 'CHF',
    unit: 'TRY',
    badge: 'CHF/TRY',
    icon: Coins,
    badgeVariant: 'info' as const,
    description: 'İsviçre Frangı / Türk Lirası TCMB Kuru',
  },
  JPY: {
    name: 'Japon Yeni',
    symbol: '¥',
    unit: 'TRY',
    badge: 'JPY/TRY',
    icon: Coins,
    badgeVariant: 'danger' as const,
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
  const { t } = useTranslation(['modals', 'common']);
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
    badgeVariant: 'neutral' as const,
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
    <Modal
      isOpen={isOpen}
      onClose={onClose}
      title={t('modals:currencyDetail.title', 'Döviz / Kur Detayı')}
      maxWidth="max-w-xl"
    >
      {isMarketLoading ? (
        <div className="space-y-3 py-4" aria-busy="true">
          <Skeleton variant="card" height="100px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : (
        <div className="space-y-3">
          <div className="border-border-card bg-surface-card relative overflow-hidden rounded-xl border p-4 transition-all duration-300">
            <div className="bg-primary absolute top-0 left-0 h-1 w-full" />

            <div className="flex items-center justify-between gap-3">
              <div className="flex min-w-0 items-center gap-3">
                <div className="border-primary/30 bg-primary-muted text-primary flex h-10 w-10 shrink-0 items-center justify-center rounded-xl border">
                  <CurrencyIcon className="h-5 w-5" />
                </div>
                <div className="min-w-0">
                  <h3 className="font-heading text-text-main text-base leading-tight font-bold tracking-tight">
                    {info.name}
                  </h3>
                  <p className="text-text-muted mt-0.5 truncate text-xs" title={info.description}>
                    {info.description}
                  </p>
                </div>
              </div>

              <Badge variant={info.badgeVariant} size="sm">
                {info.badge}
              </Badge>
            </div>

            <div className="border-border-subtle mt-3 grid grid-cols-12 items-center gap-2 border-t pt-2.5">
              <div className="col-span-6 sm:col-span-5">
                <div className="text-2xs text-text-muted font-medium tracking-wider uppercase">
                  {t('modals:currencyDetail.instantRate', 'Anlık Gösterge Fiyatı')}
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
                    <Badge variant={stats.changePct >= 0 ? 'success' : 'danger'} size="sm">
                      {stats.changePct >= 0 ? '+' : ''}
                      {stats.changePct.toFixed(2)}%
                    </Badge>
                  )}
                </div>
              </div>

              <div className="border-border-subtle bg-surface-subtle col-span-6 grid grid-cols-3 gap-1 rounded-lg border p-1.5 text-center sm:col-span-7">
                <div>
                  <div className="text-2xs text-text-muted uppercase">
                    {t('modals:currencyDetail.low', {
                      label: selectedTf.label,
                      defaultValue: `${selectedTf.label} Düşük`,
                    })}
                  </div>
                  <div className="text-text-main font-mono text-xs font-bold">
                    {stats.min > 0 ? stats.min.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-2xs text-text-muted uppercase">
                    {t('modals:currencyDetail.avg', {
                      label: selectedTf.label,
                      defaultValue: `${selectedTf.label} Ort.`,
                    })}
                  </div>
                  <div className="text-text-main font-mono text-xs font-bold">
                    {stats.avg > 0 ? stats.avg.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-2xs text-text-muted uppercase">
                    {t('modals:currencyDetail.high', {
                      label: selectedTf.label,
                      defaultValue: `${selectedTf.label} Yüksek`,
                    })}
                  </div>
                  <div className="text-text-main font-mono text-xs font-bold">
                    {stats.max > 0 ? stats.max.toFixed(4) : '—'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div className="border-border-card bg-surface-card rounded-xl border p-3.5">
            <div className="mb-2 flex items-center justify-between">
              <h4 className="text-2xs text-text-secondary flex items-center gap-1.5 font-bold tracking-wider uppercase">
                <Scale className="text-primary h-3.5 w-3.5" />
                {t('modals:currencyDetail.quickConverter', 'Hızlı Dönüştürücü')}
              </h4>
              <button
                type="button"
                onClick={toggleDirection}
                className="text-2xs text-primary flex cursor-pointer items-center gap-1 font-medium hover:underline"
              >
                <ArrowRightLeft className="h-3 w-3" />
                {t('modals:currencyDetail.changeDirection', 'Yönü Değiştir')}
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
                  className="border-border-card bg-surface-input text-text-main focus:border-border-focus focus-visible:ring-primary w-full rounded-lg border px-3 py-1.5 pr-14 font-mono text-xs transition-colors focus:outline-none focus-visible:ring-2"
                  placeholder={t('modals:currencyDetail.amountPlaceholder', 'Tutar...')}
                />
                <span className="text-2xs text-text-secondary absolute top-2 right-2.5 font-bold">
                  {watchDirection === 'CURRENCY_TO_TRY' ? info.symbol : 'TRY'}
                </span>
              </div>

              <div className="border-border-card bg-surface-input flex h-[34px] min-w-0 items-center justify-between rounded-lg border px-3 py-1.5">
                <span className="text-2xs text-text-muted shrink-0 font-medium uppercase">
                  {t('modals:currencyDetail.equivalent', 'Karşılığı:')}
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
            dataLabel={t('modals:currencyDetail.rateLabel', 'Kur')}
          />

          <Button
            variant="primary"
            className="flex w-full items-center justify-center gap-2 py-2.5 font-bold tracking-wide"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(codeUpper, 'BUY', currentPrice);
            }}
          >
            <ShieldCheck className="h-4 w-4" />
            {t('modals:currencyDetail.quickTrade', 'Hızlı Alım / Satım Yap')}
          </Button>
        </div>
      )}
    </Modal>
  );
}
