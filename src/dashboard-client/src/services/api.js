import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 1800000, // 30 minutes timeout for Walk-Forward Optimization runs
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

export default api;
