import React, { useEffect, useRef, useState, useMemo } from 'react';
import { createChart, AreaSeries, createSeriesMarkers } from 'lightweight-charts';

export function TradingChart({ data = [], trades = [], height = 400 }) {
  const chartContainerRef = useRef();
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const markersPluginRef = useRef(null);
  const [error, setError] = useState(null);
  const [showTrades, setShowTrades] = useState(false);

  // useMemo for data prep
  const uniqueData = useMemo(() => {
    if (!data || data.length === 0) return [];
    const chartData = data.map(d => ({
      time: d.date, 
      value: parseFloat(d.total_value)
    })).sort((a, b) => new Date(a.time) - new Date(b.time));

    const result = [];
    let lastTime = null;
    for (const d of chartData) {
      if (d.time !== lastTime && !isNaN(d.value)) {
        result.push(d);
        lastTime = d.time;
      }
    }
    return result;
  }, [data]);

  // useMemo for trades
  const tradeMarkers = useMemo(() => {
    if (!trades || trades.length === 0) return [];
    const sortedTrades = [...trades].sort((a, b) => new Date(a.trade_date) - new Date(b.trade_date));
    
    // We get actual hex values for fallback to avoid CSS var issues in canvas if needed
    const rootStyle = getComputedStyle(document.documentElement);
    const successColor = rootStyle.getPropertyValue('--color-success') || '#22C55E';
    const dangerColor = rootStyle.getPropertyValue('--color-danger') || '#EF4444';

    return sortedTrades.map(t => {
      const isBuy = t.action.toUpperCase() === 'BUY';
      return {
        time: t.trade_date,
        position: isBuy ? 'belowBar' : 'aboveBar',
        color: isBuy ? successColor : dangerColor,
        shape: isBuy ? 'arrowUp' : 'arrowDown',
      };
    });
  }, [trades]);

  // Initialize Chart
  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart = null;
    try {
      const rootStyle = getComputedStyle(document.documentElement);
      const textColor = rootStyle.getPropertyValue('--color-chart-text') || '#CBD5E1';
      const gridColor = 'rgba(255, 255, 255, 0.05)';
      const primaryColor = rootStyle.getPropertyValue('--color-primary') || '#3B82F6';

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
        },
        crosshair: {
          mode: 1,
        }
      });

      chartRef.current = chart;

      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: primaryColor,
        topColor: 'rgba(59, 130, 246, 0.4)', // Using standard primary blue for the gradient
        bottomColor: 'rgba(59, 130, 246, 0.0)',
        lineWidth: 2,
      });
      seriesRef.current = areaSeries;
      markersPluginRef.current = createSeriesMarkers(areaSeries);

      // ResizeObserver for responsive design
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
      console.error("TradingChart Error:", e);
      setError(e.toString());
    }
  }, [height]);

  // Update Data
  useEffect(() => {
    if (seriesRef.current && uniqueData.length > 0) {
      seriesRef.current.setData(uniqueData);
    }
  }, [uniqueData]);

  // Update Markers independently without redrawing the whole chart
  useEffect(() => {
    if (!seriesRef.current || !markersPluginRef.current) return;

    try {
      if (showTrades && tradeMarkers && tradeMarkers.length > 0) {
          markersPluginRef.current.setMarkers(tradeMarkers);
      } else {
          markersPluginRef.current.setMarkers([]);
      }
    } catch (e) {
      console.warn("Could not set markers:", e);
    }
  }, [showTrades, tradeMarkers]);

  if (error) {
    return <div className="text-red-500 bg-red-100 p-4 rounded-md">Chart Error: {error}</div>;
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
        {trades && trades.length > 0 && (
          <div className="absolute top-3 right-[75px] z-10">
              <button 
                 onClick={() => setShowTrades(!showTrades)}
                 className={`px-3 py-1.5 text-xs font-semibold rounded-md transition-all duration-200 shadow-sm backdrop-blur-md border ${
                   showTrades 
                     ? 'bg-[var(--color-primary)] text-white border-[var(--color-primary-hover)] hover:bg-[var(--color-primary-hover)]' 
                     : 'bg-black/20 text-[var(--color-text-muted)] border-white/10 hover:text-white hover:bg-white/5 hover:border-white/20'
                 }`}
              >
                 {showTrades ? 'İşlemleri Gizle' : 'İşlemleri Göster'}
              </button>
          </div>
        )}
        <div ref={chartContainerRef} role="img" aria-label="Portfolio equity curve chart showing historical portfolio value" style={{ width: '100%', height: '100%' }} />
    </div>
  );
}
