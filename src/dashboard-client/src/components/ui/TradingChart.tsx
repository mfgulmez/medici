import React, { useEffect, useRef, useState, useMemo } from 'react';
import { createChart, AreaSeries, createSeriesMarkers } from 'lightweight-charts';
import { useTranslation } from 'react-i18next';
import { useChartTheme } from '../../hooks/useChartTheme';

export interface TradingChartProps {
  data?: any[];
  trades?: any[];
  height?: number;
}

export function TradingChart({ data = [], trades = [], height = 400 }: TradingChartProps) {
  const { t } = useTranslation();
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<any>(null);
  const seriesRef = useRef<any>(null);
  const markersPluginRef = useRef<any>(null);
  const [error, setError] = useState<string | null>(null);
  const [showTrades, setShowTrades] = useState(false);
  const chartTheme = useChartTheme();

  const uniqueData = useMemo(() => {
    if (!data || data.length === 0) return [];
    const chartData = data
      .map((d) => {
        const rawDate = d.date || d.timestamp || d.time;
        let dateStr = '';
        if (typeof rawDate === 'string') {
          dateStr = rawDate.split('T')[0].split(' ')[0];
        } else if (rawDate instanceof Date) {
          dateStr = rawDate.toISOString().split('T')[0];
        } else if (rawDate) {
          dateStr = String(rawDate).split(' ')[0];
        }
        const val = parseFloat(d.total_value ?? d.value ?? d.portfolio_value ?? 0);
        return {
          time: dateStr,
          value: val,
        };
      })
      .filter((d) => Boolean(d.time) && !isNaN(d.value))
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

    // Group and deduplicate trades by date to prevent stacking overlaps
    const dateActionMap = new Map<
      string,
      { date: string; isBuy: boolean; isSell: boolean; count: number }
    >();

    for (const t of trades) {
      const rawDate = t.trade_date || t.date || t.timestamp;
      let dateStr = '';
      if (typeof rawDate === 'string') {
        dateStr = rawDate.split('T')[0].split(' ')[0];
      } else if (rawDate instanceof Date) {
        dateStr = rawDate.toISOString().split('T')[0];
      } else if (rawDate) {
        dateStr = String(rawDate).split(' ')[0];
      }

      if (!dateStr) continue;

      const isBuy = t.action?.toUpperCase() === 'BUY';
      const isSell = t.action?.toUpperCase() === 'SELL';
      const existing = dateActionMap.get(dateStr) || {
        date: dateStr,
        isBuy: false,
        isSell: false,
        count: 0,
      };

      if (isBuy) existing.isBuy = true;
      if (isSell) existing.isSell = true;
      existing.count += 1;

      dateActionMap.set(dateStr, existing);
    }

    const sortedDates = Array.from(dateActionMap.values()).sort(
      (a, b) => new Date(a.date).getTime() - new Date(b.date).getTime()
    );

    const markers: any[] = [];
    for (const d of sortedDates) {
      if (d.isBuy) {
        markers.push({
          time: d.date,
          position: 'belowBar',
          color: chartTheme.success,
          shape: 'arrowUp',
          size: 1,
        });
      }
      if (d.isSell) {
        markers.push({
          time: d.date,
          position: 'aboveBar',
          color: chartTheme.danger,
          shape: 'arrowDown',
          size: 1,
        });
      }
    }

    return markers;
  }, [trades, chartTheme.success, chartTheme.danger]);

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
        },
        crosshair: {
          mode: 1,
        },
      });

      chartRef.current = chart;

      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: chartTheme.primary,
        topColor: chartTheme.primaryFill,
        bottomColor: 'transparent',
        lineWidth: 2,
      });
      seriesRef.current = areaSeries;
      markersPluginRef.current = createSeriesMarkers(areaSeries);

      // Set initial data immediately on creation
      if (uniqueData.length > 0) {
        areaSeries.setData(uniqueData);
        chart.timeScale().fitContent();
      }

      if (showTrades && tradeMarkers.length > 0) {
        try {
          markersPluginRef.current.setMarkers(tradeMarkers);
        } catch (e) {
          console.warn('Could not set markers on initial load:', e);
        }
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
        markersPluginRef.current = null;
      };
    } catch (e: any) {
      console.error('TradingChart Error:', e);
      setError(e.toString());
    }
  }, [height, chartTheme]);

  useEffect(() => {
    if (seriesRef.current && uniqueData.length > 0) {
      seriesRef.current.setData(uniqueData);
      chartRef.current?.timeScale().fitContent();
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
    return (
      <div className="border-danger-border bg-danger-subtle text-danger rounded-xl border p-4 text-xs">
        Grafik Yüklenemedi: {error}
      </div>
    );
  }

  return (
    <div className="relative w-full" style={{ height: `${height}px` }}>
      {trades && trades.length > 0 && (
        <div className="absolute top-3 right-16 z-10">
          <button
            onClick={() => setShowTrades(!showTrades)}
            className={`cursor-pointer rounded-md border px-3 py-1.5 text-xs font-semibold shadow-sm backdrop-blur-md transition-all duration-200 ${
              showTrades
                ? 'border-primary bg-primary shadow-glow-primary text-white hover:brightness-110'
                : 'border-border-card bg-surface-subtle text-text-muted hover:border-border-card-hover hover:bg-surface-subtle-hover hover:text-text-main'
            }`}
          >
            {showTrades ? 'İşlemleri Gizle' : 'İşlemleri Göster'}
          </button>
        </div>
      )}
      <div
        ref={chartContainerRef}
        role="img"
        aria-label={t('common:aria.equityCurveChart', 'Portföy Özkaynak Eğrisi Grafiği')}
        className="h-full w-full"
      />
    </div>
  );
}
