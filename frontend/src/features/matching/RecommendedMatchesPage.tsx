"use client";

import { useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { CreditCard, Save, X } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { useRecommendedMatches, useDecideOnMatch } from "@/hooks/useMatching";
import type { MatchResultRead } from "@/types/matching";

const STATUS_TONES: Record<string, "neutral" | "green" | "indigo" | "error" | "muted"> = {
  ELIGIBLE: "green",
  INELIGIBLE: "error",
  REVIEW_REQUIRED: "indigo",
};

export function RecommendedMatchesPage() {
  const { run_id } = useParams<{ run_id?: string }>();
  const [minScore, setMinScore] = useState("");

  const {
    data: results,
    isPending,
    error,
  } = useRecommendedMatches({
    run_id: run_id || undefined,
    min_score: minScore ? Number(minScore) : undefined,
    limit: 100,
  });
  const decide = useDecideOnMatch();
  const navigate = useNavigate();

  const eligible = (results ?? []).filter((r) => r.eligibility_status === "ELIGIBLE");
  const topResultComponents = eligible[0]?.ranking_components;

  const handleDecide = (result: MatchResultRead, decision: "SAVED" | "DISMISSED" | "QUOTE_REQUESTED") => {
    decide.mutate(
      { resultId: result.id, payload: { decision } },
      {
        onError: (err) => alert(err?.message ?? "Decision could not be recorded"),
      }
    );
  };

  if (isPending) return <LoadingState />;
  if (error) return <ErrorState message={error.message} />;
  if (!results || results.length === 0)
    return (
      <PageContainer>
        <PageHeader
          title="Recommended matches"
          description="Eligible, ranked matches from the latest run"
        />
        <Breadcrumbs />
        <EmptyState
          title="No recommended matches"
          description="Run a match from the dashboard; eligible matches appear here ranked by score."
        />
      </PageContainer>
    );

  return (
    <PageContainer>
      <PageHeader
        title="Recommended matches"
        description="Technically eligible matches, ranked by the documented scoring configuration"
      />
      <Breadcrumbs />

      <Card className="mt-6">
        <div className="px-6 py-4">
          <div className="flex flex-col md:flex-row md:items-center gap-4 mb-4">
            <div className="flex items-center gap-2">
              <span className="text-sm font-medium">Minimum score:</span>
              <Input
                type="number"
                placeholder="0-100"
                value={minScore}
                onChange={(e) => setMinScore(e.target.value)}
                className="w-24"
              />
            </div>
            <p className="text-sm text-circuit-secondary">
              Showing {eligible.length} eligible match{eligible.length === 1 ? "" : "s"}.
            </p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left pb-3">Rank</th>
                  <th className="text-left pb-3">Supply listing</th>
                  <th className="text-left pb-3">Score</th>
                  <th className="text-left pb-3">Delivered cost</th>
                  <th className="text-left pb-3">Distance</th>
                  <th className="text-left pb-3">Evidence</th>
                  <th className="text-left pb-3">Actions</th>
                </tr>
              </thead>
              <tbody>
                {eligible.map((result) => {
                  const cost = result.delivered_cost;
                  const distance = result.distance_estimate;
                  return (
                    <tr
                      key={result.id}
                      className="border-b border-circuit-border/50 hover:bg-circuit-surface/50 transition-colors"
                    >
                      <td className="pb-3 font-mono font-semibold">
                        #{result.rank}
                      </td>
                      <td className="pb-3">
                        <div className="font-mono text-xs">{result.supply_listing_id.slice(0, 8)}…</div>
                        <div className="text-xs text-circuit-secondary">
                          {String(result.material_profile_snapshot.profile_name ?? "")}
                        </div>
                      </td>
                      <td className="pb-3">
                        <Badge variant={STATUS_TONES[result.eligibility_status]}>
                          {result.ranking_score ? Number(result.ranking_score).toFixed(1) : "—"} / 100
                        </Badge>
                      </td>
                      <td className="pb-3">
                        {cost?.delivered_cost_total ? (
                          <>
                            <div className="font-mono text-xs">
                              {cost.currency} {Number(cost.delivered_cost_total).toLocaleString(undefined, {
                                minimumFractionDigits: 2,
                                maximumFractionDigits: 2,
                              })}
                            </div>
                            <div className="text-xs text-circuit-secondary">
                              {cost.confidence === "CONFIRMED" ? "Confirmed" : "Estimated"} ·
                              {cost.status}
                            </div>
                          </>
                        ) : (
                          <span className="text-xs text-circuit-secondary">Not estimated</span>
                        )}
                      </td>
                      <td className="pb-3">
                        {distance?.distance_km != null ? (
                          <div className="font-mono text-xs">
                            {distance.distance_km} km
                          </div>
                        ) : (
                          <span className="text-xs text-circuit-secondary">Restricted</span>
                        )}
                        <div className="text-xs text-circuit-secondary">
                          {distance?.label ? "Straight-line" : "—"}
                        </div>
                      </td>
                      <td className="pb-3">
                        <span className="text-xs font-mono">
                          {result.suitability_summary.overall_outcome ?? "—"}
                        </span>
                      </td>
                      <td className="pb-3">
                        <div className="flex items-center gap-2">
                          <Button
                            size="sm"
                            variant="outline"
                            onClick={() => navigate(`/matches/results/${result.id}`)}
                          >
                            View details
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() =>
                              handleDecide(result, result.current_decision === "SAVED" ? "DISMISSED" : "SAVED")
                            }
                          >
                            {result.current_decision === "SAVED" ? (
                              <><X className="h-3 w-3" /> Unsave</>
                            ) : (
                              <><Save className="h-3 w-3" /> Save</>
                            )}
                          </Button>
                          <Button
                            size="sm"
                            variant="ghost"
                            onClick={() => handleDecide(result, "QUOTE_REQUESTED")}
                          >
                            <CreditCard className="h-3 w-3" /> Quote
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {topResultComponents?.components && eligible.length > 0 && (
            <div className="mt-4 p-4 bg-circuit-surface rounded-lg border border-circuit-border/50">
              <h3 className="text-sm font-semibold mb-2">Score breakdown (top match)</h3>
              <p className="text-xs text-circuit-secondary mb-3">
                {topResultComponents.aggregation}. Unavailable components are
                excluded and weights renormalised.
              </p>
              <div className="grid grid-cols-2 md:grid-cols-4 gap-3 text-xs">
                {Object.entries(topResultComponents.components).map(([key, comp]) => (
                  <div key={key} className="p-2 border border-circuit-border/50 rounded">
                    <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">{comp.label}</div>
                    <div className="font-mono">
                      {comp.normalised_score == null ? "—" : (comp.normalised_score * 100).toFixed(0)}
                    </div>
                    <div className="text-[10px] text-circuit-secondary">{comp.weighted_points ?? "—"} pts</div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </Card>
    </PageContainer>
  );
}
