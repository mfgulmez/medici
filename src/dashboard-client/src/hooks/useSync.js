import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import api from '../services/api';

export function useSyncHistory() {
  return useQuery({
    queryKey: ['syncHistory'],
    queryFn: () => api.get('/sync/history')
  });
}

export function useSyncStatus() {
  return useQuery({
    queryKey: ['syncStatus'],
    queryFn: () => api.get('/sync/status'),
    refetchInterval: 5000 // Poll every 5 seconds
  });
}

export function usePendingTrades() {
  return useQuery({
    queryKey: ['pendingTrades'],
    queryFn: () => api.get('/sync/pending')
  });
}

export function useSyncConfig() {
  return useQuery({
    queryKey: ['syncConfig'],
    queryFn: () => api.get('/sync/config')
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
    }
  });
}

export function usePasteSync() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (payload) => api.post('/sync/paste', payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['syncHistory'] });
      queryClient.invalidateQueries({ queryKey: ['syncStatus'] });
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    }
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
    }
  });
}

export function useApproveTrade() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => api.post(`/sync/pending/${id}/approve`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
      queryClient.invalidateQueries({ queryKey: ['portfolio'] });
    }
  });
}

export function useRejectTrade() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: (id) => api.post(`/sync/pending/${id}/reject`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['pendingTrades'] });
    }
  });
}
