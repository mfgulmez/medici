import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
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

export function useOptimizerHistory() {
  return useQuery({
    queryKey: ['optimizer-history'],
    queryFn: () => api.get('/optimize/history').then(res => res.results || res),
  });
}

export function useOptimizerResult(resultId) {
  return useQuery({
    queryKey: ['optimizer-result', resultId],
    queryFn: () => api.get(`/optimize/result/${resultId}`).then(res => res.result || res),
    enabled: !!resultId,
  });
}

export function useRunBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (config) => api.post('/backtest/run', config),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtest-history'] });
    },
  });
}

export function useExportBacktest() {
  return useMutation({
    mutationFn: (exportReq) => api.post('/backtest/export/csv', exportReq, { responseType: 'blob' }),
  });
}

export function useRunOptimizer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (config) => api.post('/optimize/run', config),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
    },
  });
}

export function useCompareBacktests(id1, id2) {
  return useQuery({
    queryKey: ['backtest-compare', id1, id2],
    queryFn: () => api.get(`/backtest/compare?id1=${id1}&id2=${id2}`).then(res => res.comparison || res),
    enabled: !!id1 && !!id2,
  });
}

export function useDeleteBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (resultId) => api.delete(`/backtest/result/${resultId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtest-history'] });
    },
  });
}

export function useRenameBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ resultId, label }) => api.patch(`/backtest/result/${resultId}/rename`, { label }),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['backtest-history'] });
      if (variables?.resultId) {
        queryClient.invalidateQueries({ queryKey: ['backtest-result', variables.resultId] });
      }
    },
  });
}

export function useDeleteOptimizer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (resultId) => api.delete(`/optimize/result/${resultId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
    },
  });
}

export function useRenameOptimizer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ resultId, label }) => api.patch(`/optimize/result/${resultId}/rename`, { label }),
    onSuccess: (data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
      if (variables?.resultId) {
        queryClient.invalidateQueries({ queryKey: ['optimizer-result', variables.resultId] });
      }
    },
  });
}




