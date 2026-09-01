import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 1800000, // 30 minutes timeout for Walk-Forward Optimization runs
});

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp('(^| )' + name + '=([^;]+)'));
  if (match) return decodeURIComponent(match[2]);
  return null;
}

api.interceptors.request.use((config) => {
  const method = config.method ? config.method.toUpperCase() : 'GET';
  if (['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    const csrfToken = getCookie('medici_csrf');
    if (csrfToken) {
      config.headers = config.headers || {};
      config.headers['X-CSRF-Token'] = csrfToken;
    }
  }
  return config;
});

api.interceptors.response.use(
  (response) => response.data,
  (error) => {
    // Optionally handle global errors here (e.g. redirect to login on 401)
    if (error.response?.status === 401) {
      if (window.location.pathname !== '/login') {
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const subscriptionApi = {
  getStatus: () => api.get('/subscription/status'),
  getPlans: () => api.get('/subscription/plans'),
  upgrade: (plan = 'pro', interval = 'monthly') =>
    api.post('/subscription/upgrade', { plan, interval }),
  cancel: () => api.post('/subscription/cancel'),
  redeem: (voucher_code: string) => api.post('/subscription/redeem', { voucher_code }),
};

export default api;
