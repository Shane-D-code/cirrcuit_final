import { useMutation, useQueryClient } from '@tanstack/react-query';
import { userService } from '@/services/user.service';
import { useAuthStore } from '@/stores/authStore';
import type { User, UserUpdatePayload } from '@/types';

export function useUpdateProfile() {
  const setUser = useAuthStore((state) => state.setUser);
  const queryClient = useQueryClient();

  return useMutation<User, unknown, UserUpdatePayload>({
    mutationFn: userService.updateMyProfile,
    onSuccess: (user) => {
      setUser(user);
      void queryClient.invalidateQueries({ queryKey: ['audit-events'] });
    },
  });
}
