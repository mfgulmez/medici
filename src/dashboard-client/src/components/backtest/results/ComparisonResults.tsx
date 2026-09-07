import React, { useEffect, useRef } from 'react';
import { Card } from '../../ui/Card';
import { Badge } from '../../ui/Badge';
import { createChart, AreaSeries } from 'lightweight-charts';
import { useChartTheme } from '../../../hooks/useChartTheme';

export interface ComparisonResultsProps {
  compareResult?: any;
}

export function ComparisonResults({ compareResult }: ComparisonResultsProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartTheme = useChartTheme();

  useEffect(() => {
    if (!compareResult || !chartContainerRef.current) return;

    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: 'solid' as any, color: 'transparent' },
        textColor: chartTheme.textColor,
      },
      grid: {
        vertLines: { color: chartTheme.gridColorSubtle },
        horzLines: { color: chartTheme.gridColorSubtle },
      },
      timeScale: { timeVisible: true, borderColor: chartTheme.gridColor },
      rightPriceScale: { borderColor: chartTheme.gridColor },
      crosshair: { mode: 1 },
      height: 350,
    });

    const seriesA = chart.addSeries(AreaSeries, {
      lineColor: chartTheme.primary,
      topColor: chartTheme.primaryFill,
      bottomColor: 'transparent',
      lineWidth: 2,
    });

    const seriesB = chart.addSeries(AreaSeries, {
      lineColor: chartTheme.purple,
      topColor: 'rgba(168, 85, 247, 0.2)',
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
  }, [compareResult, chartTheme]);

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
      higherIsBetter: false,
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
            <span className="bg-primary h-3 w-3 rounded-full" />
            <span className="text-text-main font-semibold">
              A: {resA.label || resA.strategy || 'Test A'}
            </span>
          </div>
          <div className="flex items-center gap-2">
            <span className="bg-accent-purple h-3 w-3 rounded-full" />
            <span className="text-text-main font-semibold">
              B: {resB.label || resB.strategy || 'Test B'}
            </span>
          </div>
        </div>
        <div ref={chartContainerRef} className="w-full" />
      </Card>

      {/* Side-by-side Metrics Comparison Table */}
      <Card title="Performans & Risk Metrikleri Karşılaştırma Tablosu">
        <div className="border-border-subtle overflow-x-auto rounded-xl border">
          <table className="w-full text-left text-xs">
            <thead className="border-border-card bg-surface-subtle text-2xs border-b font-semibold tracking-wider uppercase">
              <tr>
                <th className="text-text-secondary px-4 py-3">Metrik</th>
                <th className="text-primary px-4 py-3">
                  A: {resA.label || resA.strategy || 'Test A'}
                </th>
                <th className="text-accent-purple px-4 py-3">
                  B: {resB.label || resB.strategy || 'Test B'}
                </th>
                <th className="text-text-secondary px-4 py-3 text-right">Fark / Kazanan</th>
              </tr>
            </thead>
            <tbody className="divide-border-subtle divide-y font-mono">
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
                  <tr key={idx} className="hover:bg-surface-subtle-hover transition-colors">
                    <td className="text-text-secondary px-4 py-3 font-sans font-medium">
                      {m.label}
                    </td>
                    <td
                      className={`px-4 py-3 ${winner === 'A' ? 'text-primary font-bold' : 'text-text-main'}`}
                    >
                      {m.valA}
                    </td>
                    <td
                      className={`px-4 py-3 ${winner === 'B' ? 'text-accent-purple font-bold' : 'text-text-main'}`}
                    >
                      {m.valB}
                    </td>
                    <td className="px-4 py-3 text-right">
                      {winner ? (
                        <Badge variant={winner === 'A' ? 'primary' : 'purple'} size="sm">
                          {winner === 'A' ? 'Test A Üstün' : 'Test B Üstün'}
                        </Badge>
                      ) : (
                        <span className="text-2xs text-text-muted">—</span>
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
