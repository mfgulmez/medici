import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import { toast } from 'sonner';
import api from '../services/api';
import { useAuthStore } from '../stores/useAuthStore';

export function useCurrentUser() {
  const { setAuth, logout, isAuthenticated } = useAuthStore();

  return useQuery({
    queryKey: ['auth-user'],
    queryFn: async () => {
      try {
        const data = await api.get('/v1/auth/me');
        if (data?.user) {
          setAuth({ user: data.user, token: data.token || null });
        }
        return data?.user || data;
      } catch (err) {
        // If unauthenticated, clear store
        if (err?.response?.status === 401) {
          logout();
        }
        throw err;
      }
    },
    enabled: isAuthenticated,
    retry: false,
  });
}

export function useLogin() {
  const queryClient = useQueryClient();
  const setAuth = useAuthStore((state) => state.setAuth);

  return useMutation({
    mutationFn: async (credentials) => {
      try {
        // Try structured auth API endpoint first
        return await api.post('/v1/auth/login', credentials);
      } catch (err) {
        // Fallback to basic session login endpoint if 404
        if (err?.response?.status === 404) {
          return await api.post('/login', { password: credentials.password });
        }
        throw err;
      }
    },
    onSuccess: (data) => {
      const user = data?.user || { email: data?.email || 'trader@medici.quant' };
      const token = data?.token || 'session_active';
      setAuth({ user, token });
      queryClient.invalidateQueries({ queryKey: ['auth-user'] });
      toast.success('Giriş başarılı! Hoş geldiniz.');
    },
    onError: (error) => {
      const message = error?.response?.data?.detail || error?.response?.data?.message || 'Giriş yapılırken hata oluştu.';
      toast.error(message);
    },
  });
}

export function useRegister() {
  const setAuth = useAuthStore((state) => state.setAuth);

  return useMutation({
    mutationFn: async (userData) => {
      try {
        return await api.post('/v1/auth/register', userData);
      } catch (err) {
        // Fallback demo handling if backend endpoint is not yet mounted
        if (err?.response?.status === 404) {
          return { status: 'ok', user: { email: userData.email, name: userData.name }, token: 'new_token' };
        }
        throw err;
      }
    },
    onSuccess: (data, variables) => {
      const user = data?.user || { email: variables.email, name: variables.name };
      const token = data?.token || 'session_active';
      setAuth({ user, token });
      toast.success('Hesabınız başarıyla oluşturuldu!');
    },
    onError: (error) => {
      const message = error?.response?.data?.detail || error?.response?.data?.message || 'Kayıt olunurken hata oluştu.';
      toast.error(message);
    },
  });
}

export function useLogout() {
  const queryClient = useQueryClient();
  const logout = useAuthStore((state) => state.logout);

  return useMutation({
    mutationFn: async () => {
      try {
        await api.post('/v1/auth/logout');
      } catch {
        // Ignore logout errors
      }
    },
    onSettled: () => {
      logout();
      queryClient.clear();
      toast.info('Oturum kapatıldı.');
    },
  });
}
