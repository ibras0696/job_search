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
// Each queued 401 carries both outcomes: resolve -> replay the request,
// reject -> fail it. Settling with reject is essential: if the single refresh
// fails, queued waiters must be rejected, not silently dropped (dropping left
// them pending forever, hanging the caller - e.g. the auth bootstrap).
let refreshWaiters: Array<{ resolve: () => void; reject: (err: unknown) => void }> = [];

function settleWaiters(err?: unknown): void {
  const waiters = refreshWaiters;
  refreshWaiters = [];
  waiters.forEach((w) => (err ? w.reject(err) : w.resolve()));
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
      // Wait for the in-flight refresh; if it fails, this rejects too.
      await new Promise<void>((resolve, reject) => refreshWaiters.push({ resolve, reject }));
      return client(original);
    }

    isRefreshing = true;
    try {
      await refreshToken();
      settleWaiters();
      return client(original);
    } catch (refreshError) {
      settleWaiters(refreshError);
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  },
);

export { client };
