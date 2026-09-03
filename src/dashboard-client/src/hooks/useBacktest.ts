import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../services/api';
import type { BacktestRequest, BacktestResult } from '../types/backtest';

function deduplicateHistory(raw: any): any[] {
  const list = raw?.results || raw;
  if (!Array.isArray(list)) return [];
  const seen = new Set<string>();
  const deduped: any[] = [];
  for (const item of list) {
    const id = item?.id;
    if (id && !seen.has(String(id))) {
      seen.add(String(id));
      deduped.push(item);
    } else if (!id) {
      deduped.push(item);
    }
  }
  return deduped;
}

export function useBacktestHistory() {
  return useQuery<any[]>({
    queryKey: ['backtest-history'],
    queryFn: () => api.get('/backtest/history').then(deduplicateHistory),
  });
}

export function useBacktestResult(resultId?: string | number | null) {
  return useQuery<BacktestResult | any>({
    queryKey: ['backtest-result', resultId],
    queryFn: () => api.get(`/backtest/result/${resultId}`).then((res: any) => res.result || res),
    enabled: !!resultId && !String(resultId).startsWith('opt_'),
    retry: false,
  });
}

export function useOptimizerHistory() {
  return useQuery<any[]>({
    queryKey: ['optimizer-history'],
    queryFn: () => api.get('/optimize/history').then(deduplicateHistory),
  });
}

export function useOptimizerResult(resultId?: string | number | null) {
  return useQuery<any>({
    queryKey: ['optimizer-result', resultId],
    queryFn: () => api.get(`/optimize/result/${resultId}`).then((res: any) => res.result || res),
    enabled: !!resultId,
    retry: false,
  });
}

export function useRunBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (config: BacktestRequest | Record<string, any>) =>
      api.post('/backtest/run', config).then((res: any) => res),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtest-history'] });
    },
  });
}

export function useExportBacktest() {
  return useMutation({
    mutationFn: (exportReq: Record<string, any>) =>
      api.post('/backtest/export/csv', exportReq, { responseType: 'blob' }),
  });
}

export function useRunOptimizer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (config: Record<string, any>) =>
      api.post('/optimize/run', config).then((res: any) => res),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
    },
  });
}

export function useCompareBacktests(id1?: string | number | null, id2?: string | number | null) {
  return useQuery<any>({
    queryKey: ['backtest-compare', id1, id2],
    queryFn: () =>
      api.get(`/backtest/compare?id1=${id1}&id2=${id2}`).then((res: any) => res.comparison || res),
    enabled: !!id1 && !!id2,
  });
}

export function useDeleteBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (resultId: string | number) => api.delete(`/backtest/result/${resultId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['backtest-history'] });
    },
  });
}

export function useRenameBacktest() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ resultId, label }: { resultId: string | number; label: string }) =>
      api.patch(`/backtest/result/${resultId}/rename`, { label }),
    onSuccess: (_data, variables) => {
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
    mutationFn: (resultId: string | number) => api.delete(`/optimize/result/${resultId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
    },
  });
}

export function useRenameOptimizer() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: ({ resultId, label }: { resultId: string | number; label: string }) =>
      api.patch(`/optimize/result/${resultId}/rename`, { label }),
    onSuccess: (_data, variables) => {
      queryClient.invalidateQueries({ queryKey: ['optimizer-history'] });
      if (variables?.resultId) {
        queryClient.invalidateQueries({ queryKey: ['optimizer-result', variables.resultId] });
      }
    },
  });
}
