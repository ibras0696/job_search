import axios from 'axios';
import type { AxiosError, AxiosInstance, InternalAxiosRequestConfig } from 'axios';

// Axios instance with silent-refresh: concurrent 401s queue behind a single
// /auth/refresh call, then replay (TZ §5.1, CONVENTIONS frontend §6).

const client: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  withCredentials: true,
  headers: { 'Content-Type': 'application/json' },
});

let isRefreshing = false;
let refreshWaiters: Array<() => void> = [];

function onRefreshed(): void {
  refreshWaiters.forEach((resume) => resume());
  refreshWaiters = [];
}

async function refreshToken(): Promise<void> {
  // Bare axios call (not `client`) so it bypasses this interceptor.
  await axios.post('/api/v1/auth/refresh', null, { withCredentials: true });
}

client.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as (InternalAxiosRequestConfig & { _retry?: boolean }) | undefined;

    if (error.response?.status !== 401 || !original || original._retry) {
      return Promise.reject(error);
    }
    original._retry = true;

    if (isRefreshing) {
      await new Promise<void>((resolve) => refreshWaiters.push(resolve));
      return client(original);
    }

    isRefreshing = true;
    try {
      await refreshToken();
      onRefreshed();
      return client(original);
    } catch (refreshError) {
      refreshWaiters = [];
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);

export { client };
