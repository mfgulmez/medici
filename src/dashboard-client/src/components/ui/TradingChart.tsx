import React, { useEffect, useRef, useState, useMemo } from 'react';
import { createChart, AreaSeries, createSeriesMarkers } from 'lightweight-charts';
import { getThemeColor } from '../../lib/utils';

export interface TradingChartProps {
  data?: any[];
  trades?: any[];
  height?: number;
}

export function TradingChart({ data = [], trades = [], height = 400 }: TradingChartProps) {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<any>(null);
  const seriesRef = useRef<any>(null);
  const markersPluginRef = useRef<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [showTrades, setShowTrades] = useState(false);

  const uniqueData = useMemo(() => {
    if (!data || data.length === 0) return [];
    const chartData = data
      .map((d) => ({
        time: d.date,
        value: parseFloat(d.total_value),
      }))
      .sort((a, b) => new Date(a.time).getTime() - new Date(b.time).getTime());

    const result: any[] = [];
    let lastTime: string | null = null;
    for (const d of chartData) {
      if (d.time !== lastTime && !isNaN(d.value)) {
        result.push(d);
        lastTime = d.time;
      }
    }
    return result;
  }, [data]);

  const tradeMarkers = useMemo(() => {
    if (!trades || trades.length === 0) return [];
    const sortedTrades = [...trades].sort(
      (a, b) => new Date(a.trade_date).getTime() - new Date(b.trade_date).getTime()
    );

    const successColor = getThemeColor('--color-success', '#22C55E');
    const dangerColor = getThemeColor('--color-danger', '#EF4444');

    return sortedTrades.map((t) => {
      const isBuy = t.action?.toUpperCase() === 'BUY';
      return {
        time: t.trade_date,
        position: isBuy ? 'belowBar' : 'aboveBar',
        color: isBuy ? successColor : dangerColor,
        shape: isBuy ? 'arrowUp' : 'arrowDown',
      };
    });
  }, [trades]);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart: any = null;
    try {
      const textColor = getThemeColor('--color-chart-text', '#CBD5E1');
      const gridColor = getThemeColor('--color-chart-grid', 'rgba(255, 255, 255, 0.05)');
      const primaryColor = getThemeColor('--color-primary', '#3B82F6');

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
        },
        crosshair: {
          mode: 1,
        },
      });

      chartRef.current = chart;

      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: primaryColor,
        topColor: 'rgba(59, 130, 246, 0.4)',
        bottomColor: 'rgba(59, 130, 246, 0.0)',
        lineWidth: 2,
      });
      seriesRef.current = areaSeries;
      markersPluginRef.current = createSeriesMarkers(areaSeries);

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
      console.error('TradingChart Error:', e);
      setError(e.toString());
    }
  }, [height]);

  useEffect(() => {
    if (seriesRef.current && uniqueData.length > 0) {
      seriesRef.current.setData(uniqueData);
    }
  }, [uniqueData]);

  useEffect(() => {
    if (!seriesRef.current || !markersPluginRef.current) return;

    try {
      if (showTrades && tradeMarkers && tradeMarkers.length > 0) {
        markersPluginRef.current.setMarkers(tradeMarkers);
      } else {
        markersPluginRef.current.setMarkers([]);
      }
    } catch (e) {
      console.warn('Could not set markers:', e);
    }
  }, [showTrades, tradeMarkers]);

  if (error) {
    return <div className="rounded-md bg-red-100 p-4 text-red-500">Chart Error: {error}</div>;
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
      {trades && trades.length > 0 && (
        <div className="absolute top-3 right-[75px] z-10">
          <button
            onClick={() => setShowTrades(!showTrades)}
            className={`rounded-md border px-3 py-1.5 text-xs font-semibold shadow-sm backdrop-blur-md transition-all duration-200 ${
              showTrades
                ? 'border-primary/80 bg-primary text-white hover:brightness-110'
                : 'text-text-muted border-white/10 bg-black/20 hover:border-white/20 hover:bg-white/5 hover:text-white'
            }`}
          >
            {showTrades ? 'İşlemleri Gizle' : 'İşlemleri Göster'}
          </button>
        </div>
      )}
      <div
        ref={chartContainerRef}
        role="img"
        aria-label="Portfolio equity curve chart showing historical portfolio value"
        style={{ width: '100%', height: '100%' }}
      />
    </div>
  );
}
