import { useQuery, useMutation } from '@tanstack/react-query';
import api from '../services/api';

export function useBacktestHistory() {
  return useQuery({
    queryKey: ['backtest-history'],
    queryFn: () => api.get('/backtest/history').then(res => res.results || res),
  });
}

export function useBacktestResult(resultId) {
  return useQuery({
    queryKey: ['backtest-result', resultId],
    queryFn: () => api.get(`/backtest/result/${resultId}`).then(res => res.result || res),
    enabled: !!resultId, // Only fetch if we have an ID
  });
}

export function useRunBacktest() {
  return useMutation({
    mutationFn: (config) => api.post('/backtest/run', config),
  });
}

export function useExportBacktest() {
  return useMutation({
    mutationFn: (exportReq) => api.post('/backtest/export/csv', exportReq, { responseType: 'blob' }),
  });
}

export function useRunOptimizer() {
  return useMutation({
    mutationFn: (config) => api.post('/optimize/run', config),
  });
}

export function useCompareBacktests(id1, id2) {
  return useQuery({
    queryKey: ['backtest-compare', id1, id2],
    queryFn: () => api.get(`/backtest/compare?id1=${id1}&id2=${id2}`).then(res => res.comparison || res),
    enabled: !!id1 && !!id2,
  });
}

