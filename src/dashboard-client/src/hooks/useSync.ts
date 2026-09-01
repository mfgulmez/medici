import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../services/api';

export interface SyncHistoryItem {
  id?: string | number;
  timestamp?: string;
  started_at?: string;
  completed_at?: string | null;
  source: string;
  status: string;
  summary?: string;
  error_detail?: string | null;
  details?: any;
}

export interface SyncStatus {
  is_syncing?: boolean;
  last_sync?: string;
  source?: string;
}

export interface PendingTradeItem {
  id: string | number;
  asset_code: string;
  action: string;
  quantity: number | string;
  price: number | string;
  timestamp?: string;
}

export function useSyncHistory() {
  return useQuery<SyncHistoryItem[]>({
    queryKey: ['syncHistory'],
    queryFn: () => api.get('/sync/history'),
  });
}

export function useSyncStatus() {
  return useQuery<SyncStatus>({
    queryKey: ['syncStatus'],
    queryFn: () => api.get('/sync/status'),
    refetchInterval: 5000,
  });
}

export function usePendingTrades() {
  return useQuery<PendingTradeItem[]>({
    queryKey: ['pendingTrades'],
    queryFn: () => api.get('/sync/pending'),
  });
}

export function useSyncConfig() {
  return useQuery<any>({
    queryKey: ['syncConfig'],
    queryFn: () => api.get('/sync/config'),
  });
}

export function useBrowserSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.post('/sync/browser'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['syncHistory'] });
      queryClient.invalidateQueries({ queryKey: ['syncStatus'] });
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    },
  });
}

export function usePasteSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload: any) => api.post('/sync/paste', payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['syncHistory'] });
      queryClient.invalidateQueries({ queryKey: ['syncStatus'] });
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    },
  });
}

export function useEmailSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => api.post('/sync/email'),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['syncHistory'] });
      queryClient.invalidateQueries({ queryKey: ['syncStatus'] });
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    },
  });
}

export function useApproveTrade() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (tradeId: string | number) => api.post(`/sync/approve/${tradeId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
      queryClient.invalidateQueries({ queryKey: ['trades'] });
    },
  });
}

export function useRejectTrade() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (tradeId: string | number) => api.post(`/sync/reject/${tradeId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    },
  });
}
