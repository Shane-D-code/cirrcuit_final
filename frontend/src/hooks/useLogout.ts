import { useMutation, useQueryClient } from '@tanstack/react-query';
import { useNavigate } from 'react-router-dom';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';

export function useLogout() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();

  return useMutation<void, unknown, void>({
    mutationFn: () => authService.logout(),
    onSettled: () => {
      // Clear local state even if the API call fails (for example, if the session already
      // expired). The HttpOnly cookie is cleared by the backend whenever it is reachable.
      useAuthStore.getState().clearAuth();
      queryClient.clear();
      navigate('/login', { replace: true });
    },
  });
}
