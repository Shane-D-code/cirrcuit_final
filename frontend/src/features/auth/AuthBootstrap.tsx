import { useEffect } from 'react';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';
import type { AuthSession } from '@/types';

let bootstrapPromise: Promise<AuthSession> | null = null;

/**
 * Attempts to restore a session from the HttpOnly refresh cookie exactly once at startup.
 * The shared promise keeps React StrictMode's double effect from rotating the same refresh
 * token twice.
 */
export function AuthBootstrap() {
  useEffect(() => {
    if (useAuthStore.getState().status !== 'loading') {
      return;
    }

    bootstrapPromise ??= authService.refreshSession().finally(() => {
      bootstrapPromise = null;
    });

    let active = true;
    bootstrapPromise
      .then((session) => {
        if (active) {
          useAuthStore.getState().setSession(session);
        }
      })
      .catch(() => {
        if (active) {
          useAuthStore.getState().clearAuth();
        }
      });

    return () => {
      active = false;
    };
  }, []);

  return null;
}
