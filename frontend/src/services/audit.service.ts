import { apiClient } from '@/services/api';
import type { AuditEvent } from '@/types';

export const auditService = {
  async listRecent(limit = 10): Promise<AuditEvent[]> {
    const response = await apiClient.get<AuditEvent[]>('/audit-events', {
      params: { limit },
    });
    return response.data;
  },
};
