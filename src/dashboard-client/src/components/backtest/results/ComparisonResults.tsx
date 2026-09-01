import React, { useEffect, useRef } from 'react';
import { Card } from '../../ui/Card';
import { createChart, AreaSeries } from 'lightweight-charts';
import { getThemeColor } from '../../../lib/utils';

export interface ComparisonResultsProps {
  compareResult?: any;
}

export function ComparisonResults({ compareResult }: ComparisonResultsProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!compareResult || !chartContainerRef.current) return;

    const textColor = getThemeColor('--color-chart-text', '#CBD5E1');
    const gridColor = getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)');
    const colorA = getThemeColor('--color-primary', '#3B82F6');
    const colorB = getThemeColor('--color-accent-purple', '#9333ea');

    const chart = createChart(chartContainerRef.current, {
      layout: { background: { type: 'solid' as any, color: 'transparent' }, textColor: textColor },
      grid: { vertLines: { color: gridColor }, horzLines: { color: gridColor } },
      timeScale: { timeVisible: true, borderColor: 'rgba(255, 255, 255, 0.1)' },
      rightPriceScale: { borderColor: 'rgba(255, 255, 255, 0.1)' },
      crosshair: { mode: 1 },
      height: 350,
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
      const dataA = compareResult.daily_snapshots_a
        .map((d: any) => ({ time: d.date, value: parseFloat(d.total_value) }))
        .sort((a: any, b: any) => new Date(a.time).getTime() - new Date(b.time).getTime());
      const uniqueA: any[] = [];
      let lastTimeA: string | null = null;
      for (const d of dataA) {
        if (d.time !== lastTimeA && !isNaN(d.value)) {
          uniqueA.push(d);
          lastTimeA = d.time;
        }
      }
      seriesA.setData(uniqueA);
    }

    if (compareResult.daily_snapshots_b?.length > 0) {
      const dataB = compareResult.daily_snapshots_b
        .map((d: any) => ({ time: d.date, value: parseFloat(d.total_value) }))
        .sort((a: any, b: any) => new Date(a.time).getTime() - new Date(b.time).getTime());
      const uniqueB: any[] = [];
      let lastTimeB: string | null = null;
      for (const d of dataB) {
        if (d.time !== lastTimeB && !isNaN(d.value)) {
          uniqueB.push(d);
          lastTimeB = d.time;
        }
      }
      seriesB.setData(uniqueB);
    }

    const resizeObserver = new ResizeObserver((entries) => {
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

  const resA = compareResult.result_a || {};
  const resB = compareResult.result_b || {};

  const metrics = [
    {
      label: 'Toplam Getiri',
      valA: `%${(resA.total_return ?? 0).toFixed(2)}`,
      valB: `%${(resB.total_return ?? 0).toFixed(2)}`,
      higherIsBetter: true,
      rawA: resA.total_return ?? 0,
      rawB: resB.total_return ?? 0,
    },
    {
      label: 'CAGR (Yıllık Bileşik Getiri)',
      valA: `%${(resA.cagr ?? 0).toFixed(2)}`,
      valB: `%${(resB.cagr ?? 0).toFixed(2)}`,
      higherIsBetter: true,
      rawA: resA.cagr ?? 0,
      rawB: resB.cagr ?? 0,
    },
    {
      label: 'Sharpe Oranı',
      valA: (resA.sharpe_ratio ?? 0).toFixed(2),
      valB: (resB.sharpe_ratio ?? 0).toFixed(2),
      higherIsBetter: true,
      rawA: resA.sharpe_ratio ?? 0,
      rawB: resB.sharpe_ratio ?? 0,
    },
    {
      label: 'Sortino Oranı',
      valA: (resA.sortino_ratio ?? 0).toFixed(2),
      valB: (resB.sortino_ratio ?? 0).toFixed(2),
      higherIsBetter: true,
      rawA: resA.sortino_ratio ?? 0,
      rawB: resB.sortino_ratio ?? 0,
    },
    {
      label: 'Maksimum Düşüş (Max DD)',
      valA: `%${(resA.max_drawdown ?? 0).toFixed(2)}`,
      valB: `%${(resB.max_drawdown ?? 0).toFixed(2)}`,
      higherIsBetter: false, // lower (less negative or smaller magnitude) is better
      rawA: Math.abs(resA.max_drawdown ?? 0),
      rawB: Math.abs(resB.max_drawdown ?? 0),
    },
    {
      label: 'Kazanma Oranı (Win Rate)',
      valA: `%${((resA.win_rate ?? 0) * 100).toFixed(1)}`,
      valB: `%${((resB.win_rate ?? 0) * 100).toFixed(1)}`,
      higherIsBetter: true,
      rawA: resA.win_rate ?? 0,
      rawB: resB.win_rate ?? 0,
    },
    {
      label: 'Toplam İşlem Adedi',
      valA: resA.total_trades ?? 0,
      valB: resB.total_trades ?? 0,
      higherIsBetter: null,
    },
  ];

  return (
    <div className="space-y-6">
      {/* Comparison Equity Curve Chart */}
      <Card title="Portföy Değeri Karşılaştırması (Equity Curve)">
        <div className="mb-3 flex items-center gap-6 text-xs">
          <div className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-full bg-[var(--color-primary)]"></span>
            <span className="font-semibold text-white">
              A: {resA.label || resA.strategy || 'Test A'}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="h-3 w-3 rounded-full bg-[var(--color-accent-purple)]"></span>
            <span className="font-semibold text-white">
              B: {resB.label || resB.strategy || 'Test B'}
            </span>
          </div>
        </div>
        <div ref={chartContainerRef} className="w-full" />
      </Card>

      {/* Side-by-side Metrics Comparison Table */}
      <Card title="Performans & Risk Metrikleri Karşılaştırma Tablosu">
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-white/10 text-xs text-[var(--color-text-secondary)] uppercase">
              <tr>
                <th className="py-3">Metrik</th>
                <th className="py-3 text-[var(--color-primary)]">
                  A: {resA.label || resA.strategy || 'Test A'}
                </th>
                <th className="py-3 text-[var(--color-accent-purple)]">
                  B: {resB.label || resB.strategy || 'Test B'}
                </th>
                <th className="py-3 text-right">Fark / Kazanan</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5 font-mono">
              {metrics.map((m, idx) => {
                let winner = null;
                if (m.higherIsBetter === true) {
                  if (m.rawA > m.rawB) winner = 'A';
                  else if (m.rawB > m.rawA) winner = 'B';
                } else if (m.higherIsBetter === false) {
                  if (m.rawA < m.rawB) winner = 'A';
                  else if (m.rawB < m.rawA) winner = 'B';
                }

                return (
                  <tr key={idx} className="hover:bg-white/5">
                    <td className="py-3 font-sans font-medium text-gray-300">{m.label}</td>
                    <td
                      className={`py-3 ${winner === 'A' ? 'font-bold text-[var(--color-primary)]' : 'text-gray-300'}`}
                    >
                      {m.valA}
                    </td>
                    <td
                      className={`py-3 ${winner === 'B' ? 'font-bold text-[var(--color-accent-purple)]' : 'text-gray-300'}`}
                    >
                      {m.valB}
                    </td>
                    <td className="py-3 text-right">
                      {winner ? (
                        <span
                          className={`rounded px-2 py-0.5 text-xs font-bold ${
                            winner === 'A'
                              ? 'bg-[var(--color-primary)]/20 text-[var(--color-primary)]'
                              : 'bg-[var(--color-accent-purple)]/20 text-[var(--color-accent-purple)]'
                          }`}
                        >
                          {winner === 'A' ? 'Test A Üstün' : 'Test B Üstün'}
                        </span>
                      ) : (
                        <span className="text-xs text-gray-500">—</span>
                      )}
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
