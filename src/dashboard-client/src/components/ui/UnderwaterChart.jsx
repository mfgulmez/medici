import React, { useEffect, useRef, useMemo, useState } from 'react';
import { createChart, AreaSeries } from 'lightweight-charts';
import { getThemeColor } from '../../lib/utils';

export function UnderwaterChart({ data = [], height = 250 }) {
  const chartContainerRef = useRef(null);
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const [error, setError] = useState(null);

  // Compute drawdown series from portfolio performance history
  const drawdownData = useMemo(() => {
    if (!data || data.length === 0) return [];

    let peak = -Infinity;
    const result = [];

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

    let chart = null;
    try {
      const textColor = getThemeColor('--color-chart-text', '#CBD5E1');
      const gridColor = getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)');
      const dangerColor = getThemeColor('--color-danger', '#EF4444');

      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: 'solid', color: 'transparent' },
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
          mode: 1, // Magnet mode
        }
      });

      chartRef.current = chart;

      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: dangerColor,
        topColor: 'rgba(239, 68, 68, 0.0)',
        bottomColor: 'rgba(239, 68, 68, 0.4)',
        lineWidth: 1,
      });
      seriesRef.current = areaSeries;

      // ResizeObserver
      const resizeObserver = new ResizeObserver(entries => {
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
    } catch (e) {
      console.error("UnderwaterChart Error:", e);
      setError(e.toString());
    }
  }, [height]);

  // Update Data
  useEffect(() => {
    if (seriesRef.current && drawdownData.length > 0) {
      seriesRef.current.setData(drawdownData);
    }
  }, [drawdownData]);

  if (error) {
    return <div className="text-red-500 bg-red-100 p-4 rounded-md">Underwater Chart Error: {error}</div>;
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
        <div ref={chartContainerRef} style={{ width: '100%', height: '100%' }} />
    </div>
  );
}
