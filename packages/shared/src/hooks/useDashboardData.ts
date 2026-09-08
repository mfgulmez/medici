import { useQuery } from '@tanstack/react-query';
import { api } from '../services/api';
import type { PortfolioData } from '../types/portfolio';
import type { Signal } from '../types/signals';
import type { MarketData } from '../types/market';
import type { TradeLogItem } from '../types/trades';

export function usePortfolio() {
  return useQuery<PortfolioData>({
    queryKey: ['portfolio'],
    queryFn: () => api.get('/portfolio'),
    refetchInterval: 60000,
  });
}

export function usePerformance(days: number = 30) {
  return useQuery<any[]>({
    queryKey: ['performance', days],
    queryFn: () => api.get(`/performance?days=${days}`),
  });
}

export function useSignals() {
  return useQuery<Signal[]>({
    queryKey: ['signals'],
    queryFn: () => api.get('/signals'),
  });
}

export function useMarketOverview() {
  return useQuery<MarketData>({
    queryKey: ['market'],
    queryFn: () => api.get('/market/all'),
  });
}

export function useTrades() {
  return useQuery<TradeLogItem[]>({
    queryKey: ['trades'],
    queryFn: () => api.get('/trades'),
  });
}
