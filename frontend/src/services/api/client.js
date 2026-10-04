import axios from 'axios';
import { useAuthStore } from '../auth/authStore';

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL,
  // baseURL: 'http://192.168.1.105:8000',
  headers: { 'Content-Type': 'application/json' },
});

const isAuthUrl = (url = '') => url.includes('/auth/');

api.interceptors.request.use((config) => {
  const token = useAuthStore.getState().access;
  // توکن قدیمی روی /auth/ باعث 401 می‌شود، پس فقط برای بقیه‌ی مسیرها می‌فرستیم
  if (token && !isAuthUrl(config.url)) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (res) => res,
  (error) => {
    // 401 در خود Login یعنی رمز/کد اشتباه است، نه انقضای نشست
    if (error.response?.status === 401 && !isAuthUrl(error.config?.url)) {
      useAuthStore.getState().logout();
      const target = window.location.pathname.startsWith('/admin')
        ? '/admin/login'
        : '/login';
      if (window.location.pathname !== target) window.location.assign(target);
    }
    return Promise.reject(error);
  }
);

export function getErrorMessage(error) {
  const data = error.response?.data;
  if (!data) return 'ارتباط با سرور برقرار نشد.';
  if (typeof data.detail === 'string') return data.detail;
  const first = Object.values(data)[0];
  return Array.isArray(first) ? first[0] : String(first);
}

export default api;