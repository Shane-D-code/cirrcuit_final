import {
  useMutation,
  useQuery,
  useQueryClient,
  type UseQueryOptions,
} from "@tanstack/react-query";
import { matchingService } from "@/services/matching.service";
import type {
  MatchDecisionCreate,
  MatchDecisionRead,
  MatchRunCreate,
  MatchRunRead,
  MatchResultRead,
} from "@/types/matching";

// ---------------------------------------------------------------------------
// Queries
// ---------------------------------------------------------------------------

export function useMatchingRuns(params?: {
  status?: string;
  perspective?: string;
  limit?: number;
}) {
  return useQuery<MatchRunRead[], Error>({
    queryKey: ["match-runs", params],
    queryFn: () => matchingService.listRuns(params),
    staleTime: 30_000,
  });
}

export function useMatchingRun(runId: string) {
  const options: UseQueryOptions<MatchRunRead, Error> = {
    queryKey: ["match-run", runId],
    queryFn: () => matchingService.getRun(runId),
    enabled: !!runId,
    staleTime: 30_000,
  };
  return useQuery(options);
}

export function useReEvaluationCheck() {
  return useQuery<{ run_id: string; is_stale: boolean; reasons: string[] }[], Error>({
    queryKey: ["match-re-evaluation-check"],
    queryFn: () => matchingService.reEvaluationCheck(),
    staleTime: 30_000,
  });
}

export function useRecommendedMatches(params?: {
  run_id?: string;
  min_score?: number;
  limit?: number;
}) {
  return useQuery<MatchResultRead[], Error>({
    queryKey: ["match-recommended", params],
    queryFn: () => matchingService.recommendedMatches(params),
    staleTime: 30_000,
  });
}

export function useCompareMatches(resultIds: string[]) {
  return useQuery<
    { results: MatchResultRead[]; compared_attributes: string[] },
    Error
  >({
    queryKey: ["match-compare", resultIds.sort()],
    queryFn: () => matchingService.compareMatches(resultIds),
    enabled: resultIds.length >= 2,
    staleTime: 30_000,
  });
}

export function useMatchingResult(resultId: string) {
  const options: UseQueryOptions<MatchResultRead, Error> = {
    queryKey: ["match-result", resultId],
    queryFn: () => matchingService.getResult(resultId),
    enabled: !!resultId,
    staleTime: 30_000,
  };
  return useQuery(options);
}

export function useDecisions(resultId: string) {
  return useQuery<MatchDecisionRead[], Error>({
    queryKey: ["match-decisions", resultId],
    queryFn: () => matchingService.listDecisions(resultId),
    enabled: !!resultId,
    staleTime: 30_000,
  });
}

// ---------------------------------------------------------------------------
// Mutations
// ---------------------------------------------------------------------------

export function useRunMatch() {
  const queryClient = useQueryClient();
  return useMutation<MatchRunRead, Error, MatchRunCreate>({
    mutationFn: matchingService.runMatch,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["match-runs"] });
      queryClient.invalidateQueries({ queryKey: ["match-recommended"] });
      queryClient.invalidateQueries({ queryKey: ["match-re-evaluation-check"] });
    },
  });
}

export function useInvalidateRun() {
  const queryClient = useQueryClient();
  return useMutation<MatchRunRead, Error, { runId: string; reason: string }>({
    mutationFn: ({ runId, reason }) =>
      matchingService.invalidateRun(runId, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["match-runs"] });
      queryClient.invalidateQueries({ queryKey: ["match-re-evaluation-check"] });
    },
  });
}

export function useReEvaluate() {
  const queryClient = useQueryClient();
  return useMutation<MatchRunRead[], Error, void>({
    mutationFn: () => matchingService.reEvaluateStaleRuns(),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["match-runs"] });
      queryClient.invalidateQueries({ queryKey: ["match-recommended"] });
      queryClient.invalidateQueries({ queryKey: ["match-re-evaluation-check"] });
    },
  });
}

export function useDecideOnMatch() {
  const queryClient = useQueryClient();
  return useMutation<MatchDecisionRead, Error, { resultId: string; payload: MatchDecisionCreate }>({
    mutationFn: ({ resultId, payload }) =>
      matchingService.decideOnMatch(resultId, payload),
    onSuccess: (_, variables) => {
      queryClient.invalidateQueries({ queryKey: ["match-result", variables.resultId] });
      queryClient.invalidateQueries({ queryKey: ["match-decisions", variables.resultId] });
    },
  });
}
