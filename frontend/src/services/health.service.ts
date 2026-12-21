import { apiClient } from '@/services/api';
import type { HealthResponse, ReadinessResponse } from '@/types';

export const healthService = {
  async getHealth(): Promise<HealthResponse> {
    const response = await apiClient.get<HealthResponse>('/health');
    return response.data;
  },

  async getReadiness(): Promise<ReadinessResponse> {
    const response = await apiClient.get<ReadinessResponse>('/health/ready', {
      validateStatus: (status) => status === 200 || status === 503,
    });
    return response.data;
  },
};
