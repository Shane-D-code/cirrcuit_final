import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios';
import { useAuthStore } from '@/stores/authStore';
import type { AuthSession } from '@/types';

const configuredBaseUrl = import.meta.env.VITE_API_BASE_URL ?? 'http://localhost:8000/api/v1';

export const API_BASE_URL = configuredBaseUrl.replace(/\/+$/, '');

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 300000, // 5 minutes for file uploads
  headers: { 'Content-Type': 'application/json' },
});

/** A bare client used for cookie-based refresh/logout calls without interceptors. */
export const refreshClient = axios.create({
  baseURL: API_BASE_URL,
  withCredentials: true,
  timeout: 15000,
});

interface RetriableRequestConfig extends InternalAxiosRequestConfig {
  _retry?: boolean;
}

const NO_REFRESH_ENDPOINTS = ['/auth/login', '/auth/register', '/auth/refresh'];

function isNoRefreshEndpoint(url: string | undefined): boolean {
  if (!url) {
    return false;
  }
  return NO_REFRESH_ENDPOINTS.some((endpoint) => url.endsWith(endpoint));
}

let refreshInFlight: Promise<AuthSession> | null = null;

apiClient.interceptors.request.use((config) => {
  const accessToken = useAuthStore.getState().accessToken;
  if (accessToken) {
    config.headers.set('Authorization', `Bearer ${accessToken}`);
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const originalRequest = error.config as RetriableRequestConfig | undefined;
    const status = error.response?.status;

    if (!originalRequest || status !== 401 || isNoRefreshEndpoint(originalRequest.url)) {
      return Promise.reject(error);
    }

    if (originalRequest._retry) {
      useAuthStore.getState().clearAuth();
      return Promise.reject(error);
    }

    originalRequest._retry = true;

    try {
      // Only one refresh request may be in flight. Concurrent 401s wait for it, which
      // prevents two rotations of the same refresh token from racing each other.
      refreshInFlight ??= refreshClient
        .post<AuthSession>('/auth/refresh')
        .then((response) => response.data)
        .finally(() => {
          refreshInFlight = null;
        });

      const session = await refreshInFlight;
      useAuthStore.getState().setSession(session);
      originalRequest.headers.set('Authorization', `Bearer ${session.access_token}`);
      return apiClient(originalRequest);
    } catch (refreshError) {
      useAuthStore.getState().clearAuth();
      return Promise.reject(refreshError);
    }
  },
);
