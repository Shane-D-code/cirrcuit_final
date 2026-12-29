"use client";

import { useNavigate, useParams } from "react-router-dom";
import { RefreshCw } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useMatchingRun } from "@/hooks/useMatching";

export function MatchRunPage() {
  const { runId } = useParams<{ runId: string }>();
  const navigate = useNavigate();

  const {
    data: run,
    isPending,
    error,
  } = useMatchingRun(runId ?? "");

  if (isPending) return <LoadingState />;
  if (error) return <ErrorState message={error.message} />;
  if (!run)
    return (
      <EmptyState
        title="Match run not found"
        description="The requested match run does not exist."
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
        title="Match run"
        description="Deterministic run inputs, counts, and results"
      />
      <Breadcrumbs />

      <Card className="mt-6">
        <div className="px-6 py-4">
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Status
              </div>
              {statusBadge(run.status)}
            </div>
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Candidates evaluated
              </div>
              <div className="font-mono text-lg">{run.candidates_evaluated}</div>
            </div>
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Eligible
              </div>
              <div className="font-mono text-lg">{run.eligible_count}</div>
            </div>
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Ineligible / review
              </div>
              <div className="font-mono text-lg">
                {run.ineligible_count} / {run.review_required_count}
              </div>
            </div>
          </div>
          <div className="mb-6">
            <div className="text-[10px] text-circuit-secondary uppercase tracking-wider mb-1">
              Run inputs
            </div>
            <table className="w-full text-sm border border-circuit-border/50 rounded-lg">
              <tbody>
                <tr>
                  <td className="p-3 text-circuit-secondary w-1/3">Perspective</td>
                  <td className="p-3">{run.perspective}</td>
                </tr>
                <tr>
                  <td className="p-3 text-circuit-secondary">Demand listing</td>
                  <td className="p-3 font-mono text-xs">
                    {run.demand_listing_id ?? "—"}
                  </td>
                </tr>
                <tr>
                  <td className="p-3 text-circuit-secondary">Supply listing</td>
                  <td className="p-3 font-mono text-xs">
                    {run.supply_listing_id ?? "—"}
                  </td>
                </tr>
                <tr>
                  <td className="p-3 text-circuit-secondary">Scoring config</td>
                  <td className="p-3 font-mono text-xs">
                    {run.scoring_config_version}
                  </td>
                </tr>
                <tr>
                  <td className="p-3 text-circuit-secondary">Trigger</td>
                  <td className="p-3">{run.trigger}</td>
                </tr>
                <tr>
                  <td className="p-3 text-circuit-secondary">Max distance (km)</td>
                  <td className="p-3 font-mono text-xs">
                    {run.filters?.max_distance_km != null
                      ? String(run.filters.max_distance_km)
                      : "—"}
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          {run.invalidated_at && (
            <div className="p-3 border border-[#C95454]/30 rounded-lg bg-[#C95454]/10 mb-6">
              <p className="text-sm text-[#8a2a2a]">
                This run was invalidated on{" "}
                {new Date(run.invalidated_at).toLocaleString()}{" "}
                {run.invalidation_reason ? `— ${run.invalidation_reason}` : ""}. Results are
                preserved but superseded.
              </p>
            </div>
          )}
          <div className="flex items-center justify-between">
            <div className="text-xs text-circuit-secondary">
              Match version {run.match_version} · Config {run.scoring_config_version}
            </div>
            <Button
              size="sm"
              variant="outline"
              onClick={() => window.location.reload()}
            >
              <RefreshCw className="h-3 w-3 mr-2" /> Refresh
            </Button>
          </div>
        </div>
      </Card>

      <Card className="mt-6">
        <div className="px-6 py-4">
          <h2 className="text-lg font-semibold mb-4">Results</h2>
          {run.results.length === 0 ? (
            <EmptyState
              title="No results in this run"
              description="The run was executed but produced no matching results."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr>
                    <th className="text-left pb-3">Supply listing</th>
                    <th className="text-left pb-3">Demand listing</th>
                    <th className="text-left pb-3">Eligibility</th>
                    <th className="text-left pb-3">Rank</th>
                    <th className="text-left pb-3">Score</th>
                    <th className="text-left pb-3">Delivered cost</th>
                    <th className="text-left pb-3">Distance</th>
                    <th className="text-left pb-3">Actions</th>
                  </tr>
                </thead>
                <tbody>
                  {run.results.map((result) => {
                    const cost = result.delivered_cost;
                    const distance = result.distance_estimate;
                    return (
                      <tr
                        key={result.id}
                        className="border-b border-circuit-border/50 hover:bg-circuit-surface/50 transition-colors"
                      >
                        <td className="pb-3 font-mono text-xs">
                          {result.supply_listing_id.slice(0, 8)}…
                        </td>
                        <td className="pb-3 font-mono text-xs">
                          {result.demand_listing_id.slice(0, 8)}…
                        </td>
                        <td className="pb-3">
                          <Badge variant="neutral" className="text-[9px]">
                            {result.eligibility_status}
                          </Badge>
                        </td>
                        <td className="pb-3">{result.rank ?? "—"}</td>
                        <td className="pb-3 font-mono text-xs">
                          {result.ranking_score ? Number(result.ranking_score).toFixed(1) : "—"}
                        </td>
                        <td className="pb-3">
                          {cost?.delivered_cost_total ? (
                            <span className="font-mono text-xs">
                              {cost.currency} {Number(cost.delivered_cost_total).toLocaleString(
                                undefined,
                                { minimumFractionDigits: 2, maximumFractionDigits: 2 }
                              )}
                            </span>
                          ) : (
                            <span className="text-xs text-circuit-secondary">—</span>
                          )}
                        </td>
                        <td className="pb-3">
                          {distance?.distance_km != null ? (
                            <span className="font-mono text-xs">{distance.distance_km} km</span>
                          ) : (
                            <span className="text-xs text-circuit-secondary">—</span>
                          )}
                        </td>
                        <td className="pb-3">
                          <Button
                            size="sm"
                            onClick={() =>
                              navigate(`/matches/results/${result.id}`)
                            }
                          >
                            View
                          </Button>
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </Card>
    </PageContainer>
  );
}
