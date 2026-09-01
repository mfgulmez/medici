import React from 'react';
import { Line } from 'react-chartjs-2';
import { getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';
import { TIMEFRAMES, type TimeframeConfig } from '../../hooks/usePriceHistoryStats';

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
  fallbackColor = '#3B82F6',
  fallbackNode = null,
}: PriceHistoryChartProps) {
  return (
    <div className="rounded-xl border border-[rgba(255,255,255,0.05)] bg-[rgba(255,255,255,0.03)] p-3">
      <div className="mb-2 flex items-center justify-between">
        <h4 className="text-text-secondary text-xs font-bold tracking-wider uppercase">
          {selectedTf.title} Fiyat Trendi
        </h4>
        <div
          className="flex gap-1 rounded-lg border border-white/10 bg-black/40 p-1"
          role="group"
          aria-label="Zaman Aralığı"
        >
          {TIMEFRAMES.map((tf) => (
            <button
              key={tf.id}
              type="button"
              onClick={() => setTimeframe(tf.id)}
              className={`rounded px-2 py-0.5 text-[10px] font-bold transition-colors ${
                timeframe === tf.id
                  ? 'bg-primary text-white shadow'
                  : 'text-text-muted hover:text-white'
              }`}
            >
              {tf.label}
            </button>
          ))}
        </div>
      </div>

      {isHistoryLoading ? (
        <div className="flex h-36 items-center justify-center">
          <div className="border-primary h-5 w-5 animate-spin rounded-full border-2 border-t-transparent"></div>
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
                  borderColor: getThemeColor(colorVar, fallbackColor),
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
