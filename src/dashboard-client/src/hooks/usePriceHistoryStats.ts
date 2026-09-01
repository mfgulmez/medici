import { useState, useMemo } from 'react';

export interface TimeframeOption {
  id: string;
  label: string;
  days: number;
  title: string;
}
export type TimeframeConfig = TimeframeOption;

export const TIMEFRAMES: TimeframeOption[] = [
  { id: '1W', label: '1H', days: 7, title: '1 Haftalık' },
  { id: '1M', label: '1A', days: 30, title: '1 Aylık' },
  { id: '3M', label: '3A', days: 90, title: '3 Aylık' },
  { id: '1Y', label: '1Y', days: 365, title: '1 Yıllık' },
  { id: 'ALL', label: 'TÜM', days: 1095, title: 'Tüm Zamanlar' },
];

export function useTimeframe(initialTimeframe: string = '1M') {
  const [timeframe, setTimeframe] = useState<string>(initialTimeframe);
  const selectedTf = useMemo(
    () => TIMEFRAMES.find((t) => t.id === timeframe) || TIMEFRAMES[1],
    [timeframe]
  );

  const startDate = useMemo(() => {
    const d = new Date();
    d.setDate(d.getDate() - selectedTf.days);
    const year = d.getFullYear();
    const month = String(d.getMonth() + 1).padStart(2, '0');
    const day = String(d.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  }, [selectedTf.days]);

  return { timeframe, setTimeframe, selectedTf, startDate };
}

export interface PriceStats {
  min: number;
  max: number;
  avg: number;
  changePct: number;
}

export function usePriceHistoryStats(historyData: any, currentPrice: number, startDate: string) {
  const rawHistoryPoints = useMemo(() => {
    const points: any[] = historyData?.data || [];
    if (!points.length) return [];
    return points.filter((p) => p.date >= startDate).sort((a, b) => a.date.localeCompare(b.date));
  }, [historyData, startDate]);

  const normalizedHistory = useMemo(() => {
    if (!rawHistoryPoints.length) return [];
    const lastPoint = parseFloat(rawHistoryPoints[rawHistoryPoints.length - 1].price || 0);
    if (
      currentPrice > 0 &&
      lastPoint > 0 &&
      Math.abs(currentPrice - lastPoint) / lastPoint > 0.15
    ) {
      const factor = currentPrice / lastPoint;
      return rawHistoryPoints.map((p) => ({
        ...p,
        price: (parseFloat(p.price) * factor).toString(),
      }));
    }
    return rawHistoryPoints;
  }, [rawHistoryPoints, currentPrice]);

  const stats: PriceStats = useMemo(() => {
    const prices = normalizedHistory.map((p) => parseFloat(p.price)).filter((p) => p > 0);
    if (prices.length === 0) {
      return { min: currentPrice, max: currentPrice, avg: currentPrice, changePct: 0 };
    }
    const min = Math.min(...prices);
    const max = Math.max(...prices);
    const avg = prices.reduce((a, b) => a + b, 0) / prices.length;
    const firstPrice = prices[0];
    const lastPrice = prices[prices.length - 1] || currentPrice;
    const changePct = firstPrice > 0 ? ((lastPrice - firstPrice) / firstPrice) * 100 : 0;

    return { min, max, avg, changePct };
  }, [normalizedHistory, currentPrice]);

  return { normalizedHistory, stats };
}
