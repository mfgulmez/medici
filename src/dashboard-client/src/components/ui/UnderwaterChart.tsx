import React, { useEffect, useRef, useMemo, useState } from 'react';
import { createChart, AreaSeries } from 'lightweight-charts';
import { useTranslation } from 'react-i18next';
import { useChartTheme } from '../../hooks/useChartTheme';

export interface UnderwaterChartProps {
  data?: any[];
  height?: number;
}

export function UnderwaterChart({ data = [], height = 250 }: UnderwaterChartProps) {
  const { t } = useTranslation();
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<any>(null);
  const seriesRef = useRef<any>(null);
  const [error, setError] = useState<string | null>(null);
  const chartTheme = useChartTheme();

  const drawdownData = useMemo(() => {
    if (!data || data.length === 0) return [];

    let peak = -Infinity;
    const rawResult: any[] = [];

    for (const point of data) {
      const val = parseFloat(point.total_value ?? point.value ?? point.portfolio_value ?? 0);
      if (val > peak) peak = val;

      const dd = peak > 0 ? ((val - peak) / peak) * 100 : 0;
      const rawDate = point.date || point.timestamp || point.time;
      if (!rawDate) continue;

      let dateStr = '';
      if (typeof rawDate === 'string') {
        dateStr = rawDate.split('T')[0].split(' ')[0];
      } else if (rawDate instanceof Date) {
        dateStr = rawDate.toISOString().split('T')[0];
      } else if (rawDate) {
        dateStr = String(rawDate).split(' ')[0];
      }

      if (dateStr && !isNaN(val)) {
        rawResult.push({ time: dateStr, value: parseFloat(dd.toFixed(2)) });
      }
    }

    rawResult.sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());

    const result: any[] = [];
    let lastTime: string | null = null;
    for (const d of rawResult) {
      if (d.time !== lastTime && !isNaN(d.value)) {
        result.push(d);
        lastTime = d.time;
      }
    }
    return result;
  }, [data]);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart: any = null;
    try {
      const containerWidth = chartContainerRef.current.clientWidth || 300;

      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: 'solid' as any, color: 'transparent' },
          textColor: chartTheme.textColor,
        },
        grid: {
          vertLines: { color: chartTheme.gridColor },
          horzLines: { color: chartTheme.gridColor },
        },
        width: containerWidth,
        height: height,
        timeScale: {
          timeVisible: true,
          borderColor: chartTheme.gridColor,
        },
        rightPriceScale: {
          borderColor: chartTheme.gridColor,
          scaleMargins: {
            top: 0.1,
            bottom: 0.0,
          },
        },
        crosshair: {
          mode: 1,
        },
      });

      chartRef.current = chart;

      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: chartTheme.danger,
        topColor: 'transparent',
        bottomColor: chartTheme.dangerFill,
        lineWidth: 1,
      });
      seriesRef.current = areaSeries;

      // Set initial data immediately on creation
      if (drawdownData.length > 0) {
        areaSeries.setData(drawdownData);
        chart.timeScale().fitContent();
      }

      const resizeObserver = new ResizeObserver((entries) => {
        if (entries.length === 0 || entries[0].target !== chartContainerRef.current) return;
        const newRect = entries[0].contentRect;
        if (newRect.width > 0) {
          chart.applyOptions({ width: newRect.width });
          chart.timeScale().fitContent();
        }
      });
      resizeObserver.observe(chartContainerRef.current);

      return () => {
        resizeObserver.disconnect();
        if (chart) {
          chart.remove();
        }
        chartRef.current = null;
        seriesRef.current = null;
      };
    } catch (e: any) {
      console.error('UnderwaterChart Error:', e);
      setError(e.toString());
    }
  }, [height, chartTheme]);

  useEffect(() => {
    if (seriesRef.current && drawdownData.length > 0) {
      seriesRef.current.setData(drawdownData);
      chartRef.current?.timeScale().fitContent();
    }
  }, [drawdownData]);

  if (error) {
    return (
      <div className="border-danger-border bg-danger-subtle text-danger rounded-xl border p-4 text-xs">
        Kayıp Grafiği Yüklenemedi: {error}
      </div>
    );
  }

  return (
    <div className="relative w-full" style={{ height: `${height}px` }}>
      <div
        ref={chartContainerRef}
        role="img"
        aria-label={t('common:aria.drawdownChart', 'Sualtı Kayıp Oranı Grafiği')}
        className="h-full w-full"
      />
    </div>
  );
}
