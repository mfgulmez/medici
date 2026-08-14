import React from 'react';
import { Line } from 'react-chartjs-2';
import { getThemeColor, formatChartLabel, formatChartTooltipTitle } from '../../lib/utils';
import { TIMEFRAMES } from '../../hooks/usePriceHistoryStats';

export function PriceHistoryChart({ 
    timeframe, 
    setTimeframe, 
    selectedTf, 
    isHistoryLoading, 
    normalizedHistory,
    dataLabel = 'Fiyat',
    colorVar = '--color-primary',
    fallbackColor = '#3B82F6',
    fallbackNode = null
}) {
  return (
    <div className="bg-[rgba(255,255,255,0.03)] border border-[rgba(255,255,255,0.05)] rounded-xl p-3">
      <div className="flex justify-between items-center mb-2">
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
         <div className="h-44">
           <Line 
              data={{
                labels: normalizedHistory.map(d => formatChartLabel(d.date, timeframe)),
                datasets: [{
                  label: dataLabel,
                  data: normalizedHistory.map(d => parseFloat(d.price)),
                  borderColor: getThemeColor(colorVar, fallbackColor),
                  backgroundColor: `color-mix(in srgb, var(${colorVar}) 10%, transparent)`,
                  fill: true,
                  tension: 0.35,
                  borderWidth: 2,
                  pointRadius: 0,
                  pointHoverRadius: 4,
                }]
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
                      label: (context) => `${dataLabel}: ₺${parseFloat(context.raw).toFixed(2)}`
                    }
                  } 
                },
                interaction: { mode: 'nearest', axis: 'x', intersect: false },
                scales: {
                  y: { 
                    ticks: { 
                      color: getThemeColor('--color-text-muted', '#8896AB'), 
                      font: { size: 10 },
                      callback: (val) => `₺${val}` 
                    }, 
                    grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.05)') } 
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
                    grid: { color: getThemeColor('--color-chart-grid', 'rgba(255,255,255,0.03)') } 
                  }
                }
              }}
            />
         </div>
      ) : fallbackNode ? (
          fallbackNode
      ) : (
         <div className="flex justify-center items-center h-40 text-xs text-[var(--color-text-muted)]">Geçmiş veri bulunamadı.</div>
      )}
    </div>
  );
}
