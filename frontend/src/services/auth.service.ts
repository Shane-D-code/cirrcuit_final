import { apiClient, refreshClient } from '@/services/api';
import type { AuthSession, LoginPayload, RegisterPayload, User } from '@/types';

export const authService = {
  async register(payload: RegisterPayload): Promise<User> {
    const response = await apiClient.post<User>('/auth/register', payload);
    return response.data;
  },

  async login(payload: LoginPayload): Promise<AuthSession> {
    const response = await apiClient.post<AuthSession>('/auth/login', payload);
    return response.data;
  },

  async refreshSession(): Promise<AuthSession> {
    const response = await refreshClient.post<AuthSession>('/auth/refresh');
    return response.data;
  },

  async logout(): Promise<void> {
    await refreshClient.post('/auth/logout');
  },

  async me(): Promise<User> {
    const response = await apiClient.get<User>('/auth/me');
    return response.data;
  },
};
