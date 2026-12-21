import { useQuery } from '@tanstack/react-query';
import { auditService } from '@/services/audit.service';

export function useAuditEvents(limit = 8, enabled = true) {
  return useQuery({
    queryKey: ['audit-events', limit],
    queryFn: () => auditService.listRecent(limit),
    staleTime: 15_000,
    enabled,
    retry: 1,
  });
}
