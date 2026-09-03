import { useQuery } from '@tanstack/react-query';
import api from '../services/api';
import type { PortfolioData } from '../types/portfolio';
import type { Signal } from '../types/signals';
import type { MarketData } from '../types/market';
import type { TradeLogItem } from '../types/trades';

export function usePortfolio() {
  return useQuery<PortfolioData>({
    queryKey: ['portfolio'],
    queryFn: () => api.get('/portfolio'),
    refetchInterval: 60000, // Refresh every minute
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

export function useKap() {
  return useQuery<any[]>({
    queryKey: ['kap'],
    queryFn: () => api.get('/kap/disclosures?limit=10'),
  });
}

export function useKapRaw(code?: string | null) {
  return useQuery<any>({
    queryKey: ['kap-raw', code],
    queryFn: () => api.get(`/kap/raw?code=${code}`),
    enabled: !!code,
  });
}

export function useMarketHistorical(assetCode?: string | null, dateVal?: string | null) {
  return useQuery<{ data?: Array<{ date: string; price: number | string }> }>({
    queryKey: ['market-historical', assetCode, dateVal],
    queryFn: () => api.get(`/market/historical?asset_code=${assetCode}&date=${dateVal}`),
    enabled: !!assetCode && !!dateVal,
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 30 * 60 * 1000, // 30 minutes
  });
}

export function useBistDetail(stockCode?: string | null) {
  return useQuery<any>({
    queryKey: ['bist-detail', stockCode],
    queryFn: () => api.get(`/market/bist/${stockCode}`),
    enabled: !!stockCode,
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
  });
}

export function useFundDetail(fundCode?: string | null) {
  return useQuery<any>({
    queryKey: ['fund-detail', fundCode],
    queryFn: () => api.get(`/market/funds/${fundCode}`),
    enabled: !!fundCode,
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
  });
}

export function useTrades() {
  return useQuery<TradeLogItem[]>({
    queryKey: ['trades'],
    queryFn: () => api.get('/trades'),
  });
}
