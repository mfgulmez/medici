import React, { useState, useMemo } from 'react';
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
  Scale
} from 'lucide-react';
import { Line } from 'react-chartjs-2';
import { Modal } from '../ui/Modal';
import { Button } from '../ui/Button';
import { Skeleton } from '../ui/Skeleton';
import { useMarketOverview, useMarketHistorical } from '../../hooks/useDashboardData';
import { getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';

const conversionSchema = z.object({
  amount: z
    .string()
    .min(1, 'Tutar giriniz')
    .refine((val) => !isNaN(parseFloat(val)) && parseFloat(val) > 0, 'Geçerli bir pozitif tutar giriniz'),
  direction: z.enum(['CURRENCY_TO_TRY', 'TRY_TO_CURRENCY']),
});

const TIMEFRAMES = [
  { id: '1W', label: '1H', days: 7, title: '1 Haftalık' },
  { id: '1M', label: '1A', days: 30, title: '1 Aylık' },
  { id: '3M', label: '3A', days: 90, title: '3 Aylık' },
  { id: '1Y', label: '1Y', days: 365, title: '1 Yıllık' },
  { id: 'ALL', label: 'TÜM', days: 1095, title: 'Tüm Zamanlar' },
];

const CURRENCY_INFO = {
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

export function CurrencyDetailModal({ isOpen, onClose, currencyCode, onTrade }) {
  const [timeframe, setTimeframe] = useState('1M');
  const selectedTf = useMemo(() => TIMEFRAMES.find((t) => t.id === timeframe) || TIMEFRAMES[1], [timeframe]);

  const rawCode = typeof currencyCode === 'object' && currencyCode !== null 
    ? currencyCode.code 
    : (currencyCode || '');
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
  
  const startDate = useMemo(() => {
    const d = new Date();
    d.setDate(d.getDate() - selectedTf.days);
    return d.toISOString().split('T')[0];
  }, [selectedTf.days]);

  const { data: historyData, isLoading: isHistoryLoading } = useMarketHistorical(
    isOpen && codeUpper ? codeUpper : null,
    startDate
  );

  const livePrice = useMemo(() => {
    if (!marketData) return 0;
    if (codeUpper === 'GOLD' || codeUpper === 'GLD' || codeUpper === 'XAU') {
      return parseFloat(marketData.gold || 0);
    }
    const currDict = marketData.currencies || {};
    if (currDict[codeUpper]) return parseFloat(currDict[codeUpper]);
    if (currDict[`${codeUpper}/TRY`]) return parseFloat(currDict[`${codeUpper}/TRY`]);
    const foundKey = Object.keys(currDict).find(
      (k) => k.toUpperCase() === codeUpper || k.toUpperCase().startsWith(codeUpper)
    );
    if (foundKey) return parseFloat(currDict[foundKey]);
    return 0;
  }, [marketData, codeUpper]);

  const rawHistoryPoints = useMemo(() => {
    const points = historyData?.data || [];
    if (!points.length) return [];
    return points
      .filter((p) => p.date >= startDate)
      .sort((a, b) => a.date.localeCompare(b.date));
  }, [historyData, startDate]);

  const normalizedHistory = useMemo(() => {
    if (!rawHistoryPoints.length) return [];
    const lastPoint = parseFloat(rawHistoryPoints[rawHistoryPoints.length - 1].price || 0);
    if (livePrice > 0 && lastPoint > 0 && Math.abs(livePrice - lastPoint) / lastPoint > 0.15) {
      const factor = livePrice / lastPoint;
      return rawHistoryPoints.map((p) => ({
        ...p,
        price: (parseFloat(p.price) * factor).toString(),
      }));
    }
    return rawHistoryPoints;
  }, [rawHistoryPoints, livePrice]);

  const currentPrice = livePrice > 0 
    ? livePrice 
    : (normalizedHistory.length ? parseFloat(normalizedHistory[normalizedHistory.length - 1].price) : 0);

  const stats = useMemo(() => {
    const prices = normalizedHistory.map((p) => parseFloat(p.price)).filter((p) => p > 0);
    if (prices.length === 0) {
      return { min: currentPrice, max: currentPrice, avg: currentPrice, changePct: 0 };
    }
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const avg = prices.reduce((a, b) => a + b, 0) / prices.length;
    const firstPrice = prices[0];
    const lastPrice = prices[prices.length - 1] || currentPrice;
    const changePct = firstPrice > 0 ? ((lastPrice - firstPrice) / firstPrice) * 100 : 0;

    return { min, max, avg, changePct };
  }, [normalizedHistory, currentPrice]);

  const {
    register,
    handleSubmit,
    watch,
    setValue,
  } = useForm({
    resolver: zodResolver(conversionSchema),
    defaultValues: {
      amount: '100',
      direction: 'CURRENCY_TO_TRY',
    },
  });

  const watchAmount = watch('amount');
  const watchDirection = watch('direction');

  const calculatedResult = useMemo(() => {
    const num = parseFloat(watchAmount);
    if (isNaN(num) || num <= 0 || !currentPrice) return null;
    if (watchDirection === 'CURRENCY_TO_TRY') {
      const val = num * currentPrice;
      const formattedVal = val.toLocaleString('tr-TR', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
      return {
        value: val,
        unit: 'TRY',
        formatted: `${formattedVal} TRY`,
        label: `${num.toLocaleString('tr-TR')} ${info.symbol} = ${formattedVal} TRY`,
      };
    } else {
      const val = num / currentPrice;
      const formattedVal = val.toLocaleString('tr-TR', { minimumFractionDigits: 4, maximumFractionDigits: 4 });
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
        <div className="py-4 space-y-3" aria-busy="true">
          <Skeleton variant="card" height="100px" />
          <Skeleton variant="card" height="180px" />
        </div>
      ) : (
        <div className="space-y-2.5">
          {/* Integrated Hero Banner & Stats */}
          <div 
            className="relative overflow-hidden rounded-xl p-3.5 border transition-all duration-300 bg-gradient-to-br from-white/[0.05] to-white/[0.02]"
            style={{ borderColor: 'rgba(255,255,255,0.08)' }}
          >
            <div 
              className="absolute top-0 left-0 w-full h-[3px]"
              style={{ backgroundColor: info.color }}
            />

            <div className="flex justify-between items-center gap-3">
              <div className="flex items-center gap-2.5 min-w-0">
                <div 
                  className="shrink-0 flex items-center justify-center w-9 h-9 rounded-xl shadow-inner"
                  style={{ backgroundColor: `${info.color}20`, color: info.color, border: `1px solid ${info.color}40` }}
                >
                  <CurrencyIcon className="w-4.5 h-4.5" />
                </div>
                <div className="min-w-0">
                  <h3 className="font-bold text-base text-[var(--color-text-main)] tracking-tight leading-tight flex items-center gap-2">
                    {info.name}
                  </h3>
                  <p className="text-[11px] text-[var(--color-text-muted)] truncate mt-0.5" title={info.description}>
                    {info.description}
                  </p>
                </div>
              </div>

              <span className="shrink-0 px-2 py-0.5 rounded-md text-[10px] font-bold uppercase tracking-wider bg-white/10 text-white border border-white/15">
                {info.badge}
              </span>
            </div>

            {/* Price & Stats Row */}
            <div className="mt-2.5 pt-2 border-t border-white/10 grid grid-cols-12 gap-2 items-center">
              <div className="col-span-6 sm:col-span-5">
                <div className="text-[9px] uppercase tracking-wider text-[var(--color-text-muted)] font-medium">
                  Anlık Gösterge Fiyatı
                </div>
                <div className="text-base font-bold font-mono tracking-tight text-[var(--color-text-main)] mt-0.5 flex items-center gap-1.5">
                  <span>{currentPrice > 0 ? currentPrice.toLocaleString('tr-TR', { minimumFractionDigits: 4, maximumFractionDigits: 4 }) : '---'}</span>
                  {stats.changePct !== 0 && (
                    <span className={`text-[10px] font-bold font-mono px-1.5 py-0.5 rounded ${
                      stats.changePct >= 0 ? 'bg-[var(--color-success)]/15 text-[var(--color-success)]' : 'bg-[var(--color-danger)]/15 text-[var(--color-danger)]'
                    }`}>
                      {stats.changePct >= 0 ? '+' : ''}{stats.changePct.toFixed(2)}%
                    </span>
                  )}
                </div>
              </div>

              <div className="col-span-6 sm:col-span-7 grid grid-cols-3 gap-1 text-center bg-black/20 p-1.5 rounded-lg border border-white/5">
                <div>
                  <div className="text-[8px] uppercase tracking-wider text-[var(--color-text-muted)]">{selectedTf.label} Düşük</div>
                  <div className="text-[11px] font-bold font-mono text-[var(--color-text-main)]">
                    {stats.min > 0 ? stats.min.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-[8px] uppercase tracking-wider text-[var(--color-text-muted)]">{selectedTf.label} Ort.</div>
                  <div className="text-[11px] font-bold font-mono text-[var(--color-text-main)]">
                    {stats.avg > 0 ? stats.avg.toFixed(4) : '—'}
                  </div>
                </div>
                <div>
                  <div className="text-[8px] uppercase tracking-wider text-[var(--color-text-muted)]">{selectedTf.label} Yüksek</div>
                  <div className="text-[11px] font-bold font-mono text-[var(--color-text-main)]">
                    {stats.max > 0 ? stats.max.toFixed(4) : '—'}
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Compact Single-Row Converter */}
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-3">
            <div className="flex justify-between items-center mb-2">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-text-secondary)] flex items-center gap-1.5">
                <Scale className="w-3.5 h-3.5 text-[var(--color-primary)]" /> Hızlı Dönüştürücü
              </h4>
              <button
                type="button"
                onClick={toggleDirection}
                className="text-[11px] text-[var(--color-primary)] hover:underline flex items-center gap-1 font-medium transition-colors"
              >
                <ArrowRightLeft className="w-3 h-3" /> Yönü Değiştir
              </button>
            </div>

            <form onSubmit={handleSubmit(() => {})} className="grid grid-cols-1 sm:grid-cols-2 gap-2 items-center">
              <div className="relative">
                <input
                  id="currency-amount-input"
                  type="number"
                  step="any"
                  {...register('amount')}
                  className="w-full bg-black/30 border border-white/10 rounded-lg px-3 py-1 text-xs text-white font-mono focus:outline-none focus:border-[var(--color-primary)] transition-colors pr-14"
                  placeholder="Tutar..."
                />
                <span className="absolute right-2.5 top-1 text-[11px] font-bold text-[var(--color-text-secondary)]">
                  {watchDirection === 'CURRENCY_TO_TRY' ? info.symbol : 'TRY'}
                </span>
              </div>

              <div className="px-3 py-1.5 rounded-lg bg-black/30 border border-white/10 flex justify-between items-center h-[32px] min-w-0">
                <span className="text-[10px] uppercase text-[var(--color-text-muted)] font-medium shrink-0">Karşılığı:</span>
                <span className="text-xs font-bold font-mono text-[var(--color-success)] truncate ml-2">
                  {calculatedResult ? calculatedResult.formatted : '—'}
                </span>
              </div>
            </form>
          </div>

          {/* Trend Chart Section with Timeframe Selector */}
          <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-3">
            <div className="flex justify-between items-center mb-1.5">
              <h4 className="text-xs font-bold uppercase tracking-wider text-[var(--color-text-secondary)]">
                {selectedTf.title} Fiyat Trendi
              </h4>
              <div className="flex bg-black/40 rounded-lg p-1 border border-white/10 gap-1" role="group" aria-label="Zaman Aralığı">
                {TIMEFRAMES.map((tf) => (
                  <button
                    key={tf.id}
                    type="button"
                    onClick={() => setTimeframe(tf.id)}
                    className={`px-2 py-0.5 text-[10px] font-bold rounded transition-colors ${
                      timeframe === tf.id
                        ? 'bg-[var(--color-primary)] text-white shadow'
                        : 'text-[var(--color-text-muted)] hover:text-white'
                    }`}
                  >
                    {tf.label}
                  </button>
                ))}
              </div>
            </div>

            {isHistoryLoading ? (
              <div className="flex justify-center items-center h-36">
                <div className="w-5 h-5 border-2 border-[var(--color-primary)] border-t-transparent rounded-full animate-spin"></div>
              </div>
            ) : normalizedHistory.length > 0 ? (
              <div className="h-36">
                <Line
                  data={{
                    labels: normalizedHistory.map((d) => formatChartLabel(d.date, timeframe)),
                    datasets: [
                      {
                        label: `${info.badge} Kuru`,
                        data: normalizedHistory.map((d) => parseFloat(d.price)),
                        borderColor: info.color || getThemeColor('--color-primary', '#3B82F6'),
                        backgroundColor: `${info.color || '#3B82F6'}15`,
                        fill: true,
                        tension: 0.35,
                        borderWidth: 2,
                        pointRadius: 0,
                        pointHoverRadius: 4,
                      },
                    ],
                  }}
                  options={{
                    responsive: true,
                    maintainAspectRatio: false,
                    plugins: {
                      legend: { display: false },
                      tooltip: {
                        mode: 'index',
                        intersect: false,
                        callbacks: {
                          title: (tooltipItems) => {
                            if (!tooltipItems.length) return '';
                            const rawDate = normalizedHistory[tooltipItems[0].dataIndex]?.date;
                            return formatChartTooltipTitle(rawDate);
                          },
                          label: (context) => `Kur: ₺${parseFloat(context.raw).toFixed(4)}`,
                        },
                      },
                    },
                    interaction: { mode: 'nearest', axis: 'x', intersect: false },
                    scales: {
                      y: {
                        ticks: {
                          color: getThemeColor('--color-text-muted', '#8896AB'),
                          font: { size: 10 },
                          callback: (val) => `₺${val}`,
                        },
                        grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.05)') },
                      },
                      x: {
                        ticks: {
                          display: true,
                          color: getThemeColor('--color-text-muted', '#8896AB'),
                          font: { size: 10 },
                          maxTicksLimit: 6,
                          maxRotation: 0,
                          autoSkip: true,
                        },
                        grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.03)') },
                      },
                    },
                  }}
                />
              </div>
            ) : (
              <div className="flex justify-center items-center h-36 text-xs text-[var(--color-text-muted)]">
                Geçmiş trend verisi bulunamadı.
              </div>
            )}
          </div>

          <Button
            variant="primary"
            className="w-full py-2.5 font-bold tracking-wide flex items-center justify-center gap-2"
            onClick={() => {
              onClose();
              if (onTrade) onTrade(codeUpper, 'BUY', currentPrice);
            }}
          >
            <ShieldCheck className="w-4 h-4" /> Hızlı Alım / Satım Yap
          </Button>
        </div>
      )}
    </Modal>
  );
}
