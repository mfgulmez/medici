import React from 'react';
import { Line } from 'react-chartjs-2';
import { useTranslation } from 'react-i18next';
import { formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';
import { TIMEFRAMES, type TimeframeConfig } from '../../hooks/usePriceHistoryStats';
import { useChartTheme } from '../../hooks/useChartTheme';
import { Skeleton } from '../ui/Skeleton';

export interface PriceHistoryItem {
  date?: string;
  price: string | number;
}

export interface PriceHistoryChartProps {
  timeframe: string;
  setTimeframe: (tf: string) => void;
  selectedTf: TimeframeConfig;
  isHistoryLoading?: boolean;
  normalizedHistory: PriceHistoryItem[];
  dataLabel?: string;
  colorVar?: string;
  fallbackColor?: string;
  fallbackNode?: React.ReactNode;
}

export function PriceHistoryChart({
  timeframe,
  setTimeframe,
  selectedTf,
  isHistoryLoading = false,
  normalizedHistory,
  dataLabel = 'Fiyat',
  colorVar = '--color-primary',
  fallbackColor,
  fallbackNode = null,
}: PriceHistoryChartProps) {
  const { t } = useTranslation();
  const chartTheme = useChartTheme();

  return (
    <div className="border-border-card bg-surface-card rounded-xl border p-3.5">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-2xs text-text-secondary font-bold tracking-wider uppercase">
          {selectedTf.title} Fiyat Trendi
        </h4>
        <div
          className="border-border-subtle bg-surface-input flex gap-1 rounded-lg border p-1"
          role="group"
          aria-label={t('common:aria.timeframeGroup', 'Zaman Aralığı Seçici')}
        >
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf.id}
              type="button"
              onClick={() => setTimeframe(tf.id)}
              className={`text-2xs cursor-pointer rounded px-2 py-0.5 font-bold transition-colors ${
                timeframe === tf.id
                  ? 'bg-primary text-white shadow-sm'
                  : 'text-text-muted hover:text-text-main'
              }`}
            >
              {tf.label}
            </button>
          ))}
        </div>
      </div>

      {isHistoryLoading ? (
        <div className="h-44 w-full pt-2">
          <Skeleton variant="card" className="h-full w-full" />
        </div>
      ) : normalizedHistory.length > 0 ? (
        <div className="h-44">
          <Line
            data={{
              labels: normalizedHistory.map((d) => formatChartLabel(d.date, timeframe)),
              datasets: [
                {
                  label: dataLabel,
                  data: normalizedHistory.map((d) => parseFloat(String(d.price))),
                  borderColor: fallbackColor || chartTheme.primary,
                  backgroundColor: `color-mix(in srgb, var(${colorVar}) 10%, transparent)`,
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
                    label: (context) =>
                      `${dataLabel}: ₺${parseFloat(String(context.raw)).toFixed(2)}`,
                  },
                },
              },
              interaction: { mode: 'nearest', axis: 'x', intersect: false },
              scales: {
                y: {
                  ticks: {
                    color: chartTheme.textColor,
                    font: { size: 10 },
                    callback: (val) => `₺${val}`,
                  },
                  grid: { color: chartTheme.gridColor },
                },
                x: {
                  ticks: {
                    display: true,
                    color: chartTheme.textColor,
                    font: { size: 10 },
                    maxTicksLimit: 6,
                    maxRotation: 0,
                    autoSkip: true,
                  },
                  grid: { color: chartTheme.gridColorSubtle },
                },
              },
            }}
          />
        </div>
      ) : fallbackNode ? (
        fallbackNode
      ) : (
        <div className="text-text-muted flex h-40 items-center justify-center text-xs">
          Geçmiş veri bulunamadı.
        </div>
      )}
    </div>
  );
}
