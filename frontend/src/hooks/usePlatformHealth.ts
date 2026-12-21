import { useQuery } from '@tanstack/react-query';
import { healthService } from '@/services/health.service';

export function usePlatformHealth() {
  const healthQuery = useQuery({
    queryKey: ['health', 'live'],
    queryFn: healthService.getHealth,
    staleTime: 30_000,
    retry: 1,
  });

  const readinessQuery = useQuery({
    queryKey: ['health', 'ready'],
    queryFn: healthService.getReadiness,
    staleTime: 30_000,
    refetchInterval: 60_000,
    retry: 1,
  });

  return { healthQuery, readinessQuery };
}
