import React, { useEffect, useRef, useMemo, useState } from 'react';
import { createChart, AreaSeries } from 'lightweight-charts';
import { getThemeColor } from '../../lib/utils';

export interface UnderwaterChartProps {
  data?: any[];
  height?: number;
}

export function UnderwaterChart({ data = [], height = 250 }: UnderwaterChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<any>(null);
  const seriesRef = useRef<any>(null);
  const [error, setError] = useState<string | null>(null);

  const drawdownData = useMemo(() => {
    if (!data || data.length === 0) return [];

    let peak = -Infinity;
    const result: any[] = [];

    for (const point of data) {
      const val = parseFloat(point.total_value || point.value || 0);
      if (val > peak) peak = val;

      const dd = peak > 0 ? ((val - peak) / peak) * 100 : 0;
      const rawDate = point.date || point.timestamp;
      if (!rawDate) continue;

      let dateStr = '';
      if (typeof rawDate === 'string') {
        dateStr = rawDate.split('T')[0];
      } else if (rawDate instanceof Date) {
        dateStr = rawDate.toISOString().split('T')[0];
      }

      if (dateStr) {
        result.push({ time: dateStr, value: parseFloat(dd.toFixed(2)) });
      }
    }
    return result;
  }, [data]);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart: any = null;
    try {
      const textColor = getThemeColor('--color-chart-text', '#CBD5E1');
      const gridColor = getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)');
      const dangerColor = getThemeColor('--color-danger', '#EF4444');

      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: 'solid' as any, color: 'transparent' },
          textColor: textColor,
        },
        grid: {
          vertLines: { color: gridColor },
          horzLines: { color: gridColor },
        },
        width: chartContainerRef.current.clientWidth,
        height: height,
        timeScale: {
          timeVisible: true,
          borderColor: 'rgba(255, 255, 255, 0.1)',
        },
        rightPriceScale: {
          borderColor: 'rgba(255, 255, 255, 0.1)',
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
        lineColor: dangerColor,
        topColor: 'rgba(239, 68, 68, 0.0)',
        bottomColor: 'rgba(239, 68, 68, 0.4)',
        lineWidth: 1,
      });
      seriesRef.current = areaSeries;

      const resizeObserver = new ResizeObserver((entries) => {
        if (entries.length === 0 || entries[0].target !== chartContainerRef.current) return;
        const newRect = entries[0].contentRect;
        chart.applyOptions({ width: newRect.width, height: newRect.height || height });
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
  }, [height]);

  useEffect(() => {
    if (seriesRef.current && drawdownData.length > 0) {
      seriesRef.current.setData(drawdownData);
    }
  }, [drawdownData]);

  if (error) {
    return (
      <div className="rounded-md bg-red-100 p-4 text-red-500">Underwater Chart Error: {error}</div>
    );
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
      <div
        ref={chartContainerRef}
        role="img"
        aria-label="Underwater drawdown percentage chart"
        style={{ width: '100%', height: '100%' }}
      />
    </div>
  );
}
