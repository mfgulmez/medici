import axios, { type AxiosInstance } from 'axios';

export const api: AxiosInstance = axios.create({
  baseURL: '/api',
  timeout: 1800000, // 30 minutes timeout for Walk-Forward Optimization runs
  withCredentials: true,
});

function getCookie(name: string): string | null {
  if (typeof document === 'undefined') return null;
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
    if (error.response?.status === 401 && typeof window !== 'undefined') {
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

export const strategyApi = {
  promoteStudy: (
    studyId: string,
    name: string,
    taxonomy: string,
    params?: Record<string, any>,
    dsr_p_value?: number | null,
    plateau_breadth?: number | null,
    cliff_risk?: number | null
  ) =>
    api.post(`/strategies/promote/${studyId}`, {
      name,
      taxonomy,
      params,
      dsr_p_value,
      plateau_breadth,
      cliff_risk,
    }),
  getProfiles: (taxonomy?: string, status?: string) =>
    api.get('/strategies/profiles', { params: { taxonomy, status } }),
  activateProfile: (profileId: string) => api.post(`/strategies/activate/${profileId}`),
  rollbackProfile: (taxonomy: string) => api.post(`/strategies/rollback/${taxonomy}`),
};

export const shadowApi = {
  getTelemetry: (profileId: string) => api.get(`/shadow/telemetry/${profileId}`),
  runCycle: () => api.post('/shadow/cycle'),
};

export const portfolioApi = {
  getKillSwitch: () => api.get('/portfolio/kill-switch'),
  setKillSwitch: (tripped: boolean, reason?: string, trippedBy?: string) =>
    api.post('/portfolio/kill-switch', { tripped, reason, tripped_by: trippedBy }),
  getModelPortfolios: () => api.get('/portfolio/model-portfolios'),
  getActiveModelPortfolio: () => api.get('/portfolio/model-portfolios/active'),
  createModelPortfolio: (data: Record<string, any>) =>
    api.post('/portfolio/model-portfolios', data),
  activateModelPortfolio: (portfolioId: string) =>
    api.post(`/portfolio/model-portfolios/${portfolioId}/activate`),
  deleteModelPortfolio: (portfolioId: string) =>
    api.delete(`/portfolio/model-portfolios/${portfolioId}`),
};

export const modelPortfolioApi = {
  list: () => api.get('/portfolio/model-portfolios'),
  getActive: () => api.get('/portfolio/model-portfolios/active'),
  create: (data: Record<string, any>) => api.post('/portfolio/model-portfolios', data),
  activate: (portfolioId: string) =>
    api.post(`/portfolio/model-portfolios/${portfolioId}/activate`),
  delete: (portfolioId: string) => api.delete(`/portfolio/model-portfolios/${portfolioId}`),
};

export default api;
