import React, { useEffect, useRef } from 'react';
import { Card } from '../../ui/Card';
import { createChart, AreaSeries } from 'lightweight-charts';
import { getThemeColor } from '../../../lib/utils';

export function ComparisonResults({ compareResult }) {
  const chartContainerRef = useRef(null);

  useEffect(() => {
    if (!compareResult || !chartContainerRef.current) return;
    
    const textColor = getThemeColor('--color-chart-text', '#CBD5E1');
    const gridColor = getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)');
    const colorA = getThemeColor('--color-primary', '#3B82F6');
    const colorB = getThemeColor('--color-accent-purple', '#9333ea');

    const chart = createChart(chartContainerRef.current, {
        layout: { background: { type: 'solid', color: 'transparent' }, textColor: textColor },
        grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
        timeScale: { timeVisible: true, borderColor: 'rgba(255, 255, 255, 0.1)' },
        rightPriceScale: { borderColor: 'rgba(255, 255, 255, 0.1)' },
        crosshair: { mode: 1 },
        height: 350
    });

    const seriesA = chart.addSeries(AreaSeries, {
        lineColor: colorA,
        topColor: 'rgba(59, 130, 246, 0.2)',
        bottomColor: 'transparent',
        lineWidth: 2,
    });
    
    const seriesB = chart.addSeries(AreaSeries, {
        lineColor: colorB,
        topColor: 'rgba(139, 92, 246, 0.2)',
        bottomColor: 'transparent',
        lineWidth: 2,
    });
    
    if (compareResult.daily_snapshots_a?.length > 0) {
        // Prepare and deduplicate data
        const dataA = compareResult.daily_snapshots_a.map(d => ({time: d.date, value: parseFloat(d.total_value)})).sort((a, b) => new Date(a.time) - new Date(b.time));
        const uniqueA = [];
        let lastTimeA = null;
        for (const d of dataA) {
          if (d.time !== lastTimeA && !isNaN(d.value)) {
            uniqueA.push(d);
            lastTimeA = d.time;
          }
        }
        seriesA.setData(uniqueA);
    }
    
    if (compareResult.daily_snapshots_b?.length > 0) {
        const dataB = compareResult.daily_snapshots_b.map(d => ({time: d.date, value: parseFloat(d.total_value)})).sort((a, b) => new Date(a.time) - new Date(b.time));
        const uniqueB = [];
        let lastTimeB = null;
        for (const d of dataB) {
          if (d.time !== lastTimeB && !isNaN(d.value)) {
            uniqueB.push(d);
            lastTimeB = d.time;
          }
        }
        seriesB.setData(uniqueB);
    }
    
    const resizeObserver = new ResizeObserver(entries => {
      if (entries.length === 0 || entries[0].target !== chartContainerRef.current) return;
      const newRect = entries[0].contentRect;
      chart.applyOptions({ width: newRect.width });
    });
    resizeObserver.observe(chartContainerRef.current);
    
    return () => {
        resizeObserver.disconnect();
        chart.remove();
    };
  }, [compareResult]);

  if (!compareResult) return null;

  const metrics = ['total_return_pct', 'sharpe_ratio', 'max_drawdown_pct', 'sortino_ratio', 'calmar_ratio', 'win_rate', 'profit_factor'];
  const formatMetric = (m, val) => {
      if (val === undefined || val === null) return '-';
      if (m.includes('pct') || m === 'win_rate') return `${val.toFixed(2)}%`;
      return val.toFixed(2);
  };

  return (
    <div className="space-y-6">
      <Card title="Overlaid Equity Curves" className="min-h-[400px]">
        <div ref={chartContainerRef} style={{ width: '100%', height: '350px' }} />
      </Card>
      
      <Card title="Full Metrics Comparison">
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead className="text-xs uppercase bg-black/20 text-[var(--color-text-secondary)] border-b border-[var(--color-card-border)]">
              <tr>
                <th className="px-4 py-3">Metric</th>
                <th className="px-4 py-3 text-[#3B82F6]">Backtest A</th>
                <th className="px-4 py-3 text-[#8B5CF6]">Backtest B</th>
                <th className="px-4 py-3">Delta</th>
              </tr>
            </thead>
            <tbody>
              {metrics.map(m => {
                  const valA = compareResult.result_a?.[m];
                  const valB = compareResult.result_b?.[m];
                  const diff = compareResult.delta?.[m];
                  const isPositiveDiff = diff > 0;
                  
                  // Some metrics like max_drawdown are better when smaller, but diff is straightforward: B - A
                  // If max DD increased (B > A), diff is > 0. For drawdown, positive diff is BAD.
                  let goodDiff = isPositiveDiff;
                  if (m === 'max_drawdown_pct') goodDiff = diff < 0; 

                  return (
                    <tr key={m} className="border-b border-white/5 last:border-0 hover:bg-white/5 transition-colors">
                      <td className="px-4 py-3 font-medium text-white">{m.replace(/_/g, ' ').toUpperCase()}</td>
                      <td className="px-4 py-3 text-[#3B82F6]">{formatMetric(m, valA)}</td>
                      <td className="px-4 py-3 text-[#8B5CF6]">{formatMetric(m, valB)}</td>
                      <td className={`px-4 py-3 ${diff ? (goodDiff ? 'text-[var(--color-success)]' : 'text-[var(--color-danger)]') : 'text-gray-400'}`}>
                        {diff > 0 ? '+' : ''}{formatMetric(m, diff)}
                      </td>
                    </tr>
                  );
              })}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}
