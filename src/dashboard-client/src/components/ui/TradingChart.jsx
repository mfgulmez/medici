import React, { useEffect, useRef, useState } from 'react';
import { createChart, AreaSeries, createSeriesMarkers } from 'lightweight-charts';

export function TradingChart({ data = [], trades = [], height = 400 }) {
  const chartContainerRef = useRef();
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const markersPluginRef = useRef(null);
  const [error, setError] = useState(null);
  const [showTrades, setShowTrades] = useState(false);

  // Initialize Chart and Data
  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart = null;
    try {
      // Create Chart
      chart = createChart(chartContainerRef.current, {
        layout: {
          background: { type: 'solid', color: 'transparent' },
          textColor: '#94A3B8',
        },
        grid: {
          vertLines: { color: 'rgba(255, 255, 255, 0.05)' },
          horzLines: { color: 'rgba(255, 255, 255, 0.05)' },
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
          mode: 1, // Magnet mode
        }
      });

      chartRef.current = chart;

      // Main Area Series for Portfolio Equity Curve
      const areaSeries = chart.addSeries(AreaSeries, {
        lineColor: '#3B82F6', // var(--color-primary)
        topColor: 'rgba(59, 130, 246, 0.4)',
        bottomColor: 'rgba(59, 130, 246, 0.0)',
        lineWidth: 2,
      });
      seriesRef.current = areaSeries;
      markersPluginRef.current = createSeriesMarkers(areaSeries);

      // Format Data
      const chartData = data.map(d => ({
        time: d.date, 
        value: parseFloat(d.total_value)
      })).sort((a, b) => new Date(a.time) - new Date(b.time));

      // Remove duplicates or invalid data
      const uniqueData = [];
      let lastTime = null;
      for (const d of chartData) {
        if (d.time !== lastTime && !isNaN(d.value)) {
          uniqueData.push(d);
          lastTime = d.time;
        }
      }

      if (uniqueData.length > 0) {
        areaSeries.setData(uniqueData);
      }

      // Handle Resize
      const handleResize = () => {
        if (chartContainerRef.current) {
          chart.applyOptions({ width: chartContainerRef.current.clientWidth });
        }
      };
      
      window.addEventListener('resize', handleResize);

      return () => {
        window.removeEventListener('resize', handleResize);
        if (chart) {
            chart.remove();
        }
        chartRef.current = null;
        seriesRef.current = null;
      };
    } catch (e) {
      console.error("TradingChart Error:", e);
      setError(e.toString());
      if (chart) {
        try { chart.remove(); } catch (err) {}
      }
    }
  }, [data, height]); // Re-run only when chart data or height changes

  // Update Markers independently without redrawing the whole chart
  useEffect(() => {
    if (!seriesRef.current) return;

    try {
      if (showTrades && trades && trades.length > 0) {
          const markers = [];
          
          // Lightweight charts requires markers to be sorted by time
          const sortedTrades = [...trades].sort((a, b) => new Date(a.trade_date) - new Date(b.trade_date));
          
          sortedTrades.forEach(t => {
              const isBuy = t.action.toUpperCase() === 'BUY';
              markers.push({
                  time: t.trade_date,
                  position: isBuy ? 'belowBar' : 'aboveBar',
                  color: isBuy ? '#22C55E' : '#EF4444', 
                  shape: isBuy ? 'arrowUp' : 'arrowDown',
                  // Text removed to prevent massive chart clutter (Industry Standard)
              });
          });
          
          if (markersPluginRef.current) markersPluginRef.current.setMarkers(markers);
      } else {
          // Clear markers
          if (markersPluginRef.current) markersPluginRef.current.setMarkers([]);
      }
    } catch (e) {
      console.warn("Could not set markers:", e);
    }
  }, [showTrades, trades]);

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
        <div ref={chartContainerRef} style={{ width: '100%', height: '100%' }} />
    </div>
  );
}
