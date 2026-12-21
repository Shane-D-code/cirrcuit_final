import { useAuthStore } from '@/stores/authStore';
import type { UserRole } from '@/types';

export function useCurrentUser() {
  return useAuthStore((state) => state.user);
}

export function useHasRole(...roles: UserRole[]): boolean {
  const user = useAuthStore((state) => state.user);
  return user !== null && roles.includes(user.role);
}
