import React, { useEffect, useRef, useState } from 'react';
import { createChart, AreaSeries } from 'lightweight-charts';

export function UnderwaterChart({ data = [], height = 150 }) {
  const chartContainerRef = useRef();
  const chartRef = useRef(null);
  const seriesRef = useRef(null);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!chartContainerRef.current) return;

    let chart = null;
    try {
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
        lineColor: '#EF4444', // Red for drawdowns
        topColor: 'rgba(239, 68, 68, 0.0)',
        bottomColor: 'rgba(239, 68, 68, 0.4)',
        lineWidth: 1,
      });
      seriesRef.current = areaSeries;

      // Calculate Drawdown Data
      let peak = 0;
      const chartData = data.map(d => ({
        time: d.date, 
        value: parseFloat(d.total_value)
      })).sort((a, b) => new Date(a.time) - new Date(b.time));

      const uniqueData = [];
      let lastTime = null;
      for (const d of chartData) {
        if (d.time !== lastTime && !isNaN(d.value)) {
          if (d.value > peak) {
            peak = d.value;
          }
          const drawdown = peak > 0 ? ((d.value - peak) / peak) * 100 : 0;
          uniqueData.push({ time: d.time, value: drawdown });
          lastTime = d.time;
        }
      }

      if (uniqueData.length > 0) {
        areaSeries.setData(uniqueData);
      }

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
      console.error("UnderwaterChart Error:", e);
      setError(e.toString());
      if (chart) {
        try { chart.remove(); } catch (err) {}
      }
    }
  }, [data, height]);

  if (error) {
    return <div className="text-red-500 bg-red-100 p-4 rounded-md">Underwater Chart Error: {error}</div>;
  }

  return (
    <div style={{ position: 'relative', width: '100%', height: `${height}px` }}>
        <div ref={chartContainerRef} style={{ width: '100%', height: '100%' }} />
    </div>
  );
}
