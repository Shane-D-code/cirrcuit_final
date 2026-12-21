import { create } from 'zustand';
import type { AuthSession, AuthStatus, User } from '@/types';

interface AuthState {
  user: User | null;
  accessToken: string | null;
  status: AuthStatus;
  setSession: (session: AuthSession) => void;
  setAccessToken: (accessToken: string) => void;
  setUser: (user: User) => void;
  clearAuth: () => void;
}

/**
 * Authentication state is intentionally kept in memory only. The access token is never
 * written to localStorage or sessionStorage; the HttpOnly refresh cookie restores sessions.
 */
export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  accessToken: null,
  status: 'loading',
  setSession: (session) =>
    set({
      user: session.user,
      accessToken: session.access_token,
      status: 'authenticated',
    }),
  setAccessToken: (accessToken) => set({ accessToken }),
  setUser: (user) => set({ user }),
  clearAuth: () => set({ user: null, accessToken: null, status: 'unauthenticated' }),
}));
