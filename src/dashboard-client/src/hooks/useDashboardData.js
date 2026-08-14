import { useQuery } from '@tanstack/react-query';
import api from '../services/api';

export function usePortfolio() {
  return useQuery({
    queryKey: ['portfolio'],
    queryFn: () => api.get('/portfolio'),
    refetchInterval: 60000, // Refresh every minute
  });
}

export function usePerformance(days = 30) {
  return useQuery({
    queryKey: ['performance', days],
    queryFn: () => api.get(`/performance?days=${days}`),
  });
}

export function useSignals() {
  return useQuery({
    queryKey: ['signals'],
    queryFn: () => api.get('/signals'),
  });
}

export function useMarketOverview() {
  return useQuery({
    queryKey: ['market'],
    queryFn: () => api.get('/market/all'),
  });
}

export function useKap() {
  return useQuery({
    queryKey: ['kap'],
    queryFn: () => api.get('/kap/disclosures?limit=10'),
  });
}

export function useKapRaw(code) {
  return useQuery({
    queryKey: ['kap-raw', code],
    queryFn: () => api.get(`/kap/raw?code=${code}`),
    enabled: !!code,
  });
}

export function useMarketHistorical(assetCode, dateVal) {
  return useQuery({
    queryKey: ['market-historical', assetCode, dateVal],
    queryFn: () => api.get(`/market/historical?asset_code=${assetCode}&date=${dateVal}`),
    enabled: !!assetCode && !!dateVal,
    staleTime: 5 * 60 * 1000, // 5 minutes
    gcTime: 30 * 60 * 1000, // 30 minutes
  });
}

export function useTrades() {
  return useQuery({
    queryKey: ['trades'],
    queryFn: () => api.get('/trades'),
  });
}


