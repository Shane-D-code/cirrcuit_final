"use client";

import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useMatchingRuns, useInvalidateRun } from "@/hooks/useMatching";

export function MatchHistoryPage() {
  const {
    data: runs,
    isPending,
    error,
  } = useMatchingRuns({ limit: 50 });
  const invalidate = useInvalidateRun();

  if (isPending) return <LoadingState />;
  if (error) return <ErrorState message={error.message} />;
  if (!runs || runs.length === 0)
    return (
      <EmptyState
        title="No match runs yet"
        description="Run a match from the dashboard to see your run history here."
      />
    );

  const statusBadge = (status: string) => {
    const variant =
      status === "COMPLETED"
        ? "success"
        : status === "INVALIDATED"
          ? "error"
          : "muted";
    return <Badge variant={variant}>{status}</Badge>;
  };

  return (
    <PageContainer>
      <PageHeader
        title="Match history"
        description="Append-only match run history. Runs are never silently overwritten."
      />
      <Breadcrumbs />

      <Card className="mt-6">
        <div className="px-6 py-4">
          <h2 className="text-lg font-semibold mb-4">Runs</h2>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left pb-3">Run</th>
                  <th className="text-left pb-3">Perspective</th>
                  <th className="text-left pb-3">Status</th>
                  <th className="text-center pb-3">Candidates</th>
                  <th className="text-center pb-3">Eligible</th>
                  <th className="text-center pb-3">Ineligible</th>
                  <th className="text-center pb-3">Review</th>
                  <th className="text-left pb-3">Config version</th>
                  <th className="text-left pb-3">Trigger</th>
                  <th className="text-left pb-3">Created</th>
                  <th className="text-left pb-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {runs.map((run) => (
                  <tr
                    key={run.id}
                    className="border-b border-circuit-border/50 hover:bg-circuit-surface/50 transition-colors"
                  >
                    <td className="pb-3 font-mono text-xs">
                      {run.id.slice(0, 8)}…
                      {run.supersedes_run_id && (
                        <span className="text-[10px] text-circuit-secondary ml-2">
                          supersedes {run.supersedes_run_id.slice(0, 6)}…
                        </span>
                      )}
                    </td>
                    <td className="pb-3 text-capitalize">{run.perspective}</td>
                    <td className="pb-3">{statusBadge(run.status)}</td>
                    <td className="pb-3 text-center">{run.candidates_evaluated}</td>
                    <td className="pb-3 text-center">{run.eligible_count}</td>
                    <td className="pb-3 text-center">{run.ineligible_count}</td>
                    <td className="pb-3 text-center">{run.review_required_count}</td>
                    <td className="pb-3 text-xs font-mono">{run.scoring_config_version}</td>
                    <td className="pb-3 text-xs">{run.trigger}</td>
                    <td className="pb-3 text-xs text-circuit-secondary">
                      {new Date(run.created_at).toLocaleString()}
                    </td>
                    <td className="pb-3">
                      {run.status === "COMPLETED" ? (
                        <Button
                          size="sm"
                          variant="danger"
                          onClick={() => {
                            if (
                              window.confirm(
                                "Invalidating a run archives its results and cannot be undone. Continue?"
                              )
                            ) {
                              invalidate.mutate({
                                runId: run.id,
                                reason: "User invalidated from match history",
                              });
                            }
                          }}
                        >
                          Invalidate
                        </Button>
                      ) : (
                        <span className="text-[10px] text-circuit-secondary">
                          {run.status}
                        </span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Card>

      <div className="mt-6 text-xs text-circuit-secondary">
        Match results are immutable snapshots. Re-evaluation creates a new run that
        references (supersedes) the previous one; the previous run is marked
        INVALIDATED rather than overwritten.
      </div>
    </PageContainer>
  );
}
