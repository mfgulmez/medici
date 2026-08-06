import React, { useEffect, useRef, useState, useMemo } from 'react';
import { createChart, AreaSeries } from 'lightweight-charts';

export function UnderwaterChart({ data = [], height = 150 }) {
  const chartContainerRef = useRef();
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const [error, setError] = useState(null);

  // Calculate Drawdown Data with useMemo
  const uniqueData = useMemo(() => {
    if (!data || data.length === 0) return [];
    let peak = 0;
    const chartData = data.map(d => ({
      time: d.date, 
      value: parseFloat(d.total_value)
    })).sort((a, b) => new Date(a.time) - new Date(b.time));

    const result = [];
    let lastTime = null;
    for (const d of chartData) {
      if (d.time !== lastTime && !isNaN(d.value)) {
        if (d.value > peak) {
          peak = d.value;
        }
        const drawdown = peak > 0 ? ((d.value - peak) / peak) * 100 : 0;
        result.push({ time: d.time, value: drawdown });
        lastTime = d.time;
      }
    }
    return result;
  }, [data]);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart = null;
    try {
      const rootStyle = getComputedStyle(document.documentElement);
      const textColor = rootStyle.getPropertyValue('--color-chart-text') || '#94A3B8';
      const gridColor = 'rgba(255, 255, 255, 0.05)';
      const dangerColor = rootStyle.getPropertyValue('--color-danger') || '#EF4444';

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
    if (seriesRef.current && uniqueData.length > 0) {
      seriesRef.current.setData(uniqueData);
    }
  }, [uniqueData]);

  if (error) {
    return <div className="text-red-500 bg-red-100 p-4 rounded-md">Underwater Chart Error: {error}</div>;
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
        <div ref={chartContainerRef} style={{ width: '100%', height: '100%' }} />
    </div>
  );
}
