import { apiClient } from '@/services/api';
import type { User, UserUpdatePayload } from '@/types';

export const userService = {
  async updateMyProfile(payload: UserUpdatePayload): Promise<User> {
    const response = await apiClient.patch<User>('/users/me', payload);
    return response.data;
  },
};
