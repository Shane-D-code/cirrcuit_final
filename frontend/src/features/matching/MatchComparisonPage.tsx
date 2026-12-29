"use client";

import { useState } from "react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useRecommendedMatches, useCompareMatches } from "@/hooks/useMatching";

function money(value: string | null) {
  if (value == null) return "—";
  return Number(value).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function MatchComparisonPage() {
  const {
    data: results,
    isPending,
    error,
  } = useRecommendedMatches({ limit: 100 });
  const [selected, setSelected] = useState<string[]>([]);

  const {
    data: comparison,
    error: compareError,
  } = useCompareMatches(selected);

  const eligible = (results ?? []).filter((r) => r.eligibility_status === "ELIGIBLE");
  const canCompare = selected.length >= 2 && selected.length <= 4;

  const toggle = (id: string) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  if (isPending) return <LoadingState />;
  if (error) return <ErrorState message={error.message} />;
  if (!eligible.length)
    return (
      <EmptyState
        title="No eligible matches available to compare"
        description="Run a match first; only technically eligible matches can be compared."
      />
    );

  return (
    <PageContainer>
      <PageHeader
        title="Side-by-side comparison"
        description="Compare two to four technically eligible matches"
      />
      <Breadcrumbs />

      <Card className="mt-6">
        <div className="px-6 py-4">
          <h2 className="text-lg font-semibold mb-4">Select matches (2–4)</h2>
          <p className="text-sm text-circuit-secondary mb-4">
            Only technically eligible matches may be compared. The comparison shows
            ranking components, delivered cost, distance and suitability evidence
            side by side.
          </p>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left pb-3 w-12"></th>
                  <th className="text-left pb-3">Supply listing</th>
                  <th className="text-left pb-3">Rank</th>
                  <th className="text-left pb-3">Score</th>
                  <th className="text-left pb-3">Delivered cost</th>
                  <th className="text-left pb-3">Distance</th>
                  <th className="text-left pb-3">Outcome</th>
                </tr>
              </thead>
              <tbody>
                {eligible.map((result) => {
                  const cost = result.delivered_cost;
                  const distance = result.distance_estimate;
                  const isSelected = selected.includes(result.id);
                  return (
                    <tr
                      key={result.id}
                      onClick={() => toggle(result.id)}
                      className={`cursor-pointer border-b border-circuit-border/50 hover:bg-circuit-surface/50 transition-colors ${
                        isSelected ? "bg-circuit-surface/30" : ""
                      }`}
                    >
                      <td className="pb-3">
                        <input
                          type="checkbox"
                          checked={isSelected}
                          onChange={(e) => {
                            e.stopPropagation();
                            toggle(result.id);
                          }}
                          disabled={!canCompare && !isSelected && selected.length >= 4}
                        />
                      </td>
                      <td className="pb-3 font-mono text-xs">
                        {result.supply_listing_id.slice(0, 8)}…
                      </td>
                      <td className="pb-3">#{result.rank}</td>
                      <td className="pb-3">
                        {result.ranking_score ? Number(result.ranking_score).toFixed(1) : "—"}
                      </td>
                      <td className="pb-3">
                        {cost?.delivered_cost_total ? (
                          <span className="font-mono text-xs">
                            {cost.currency} {money(cost.delivered_cost_total)}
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
                        <Badge variant="neutral" className="text-[9px]">
                          {result.suitability_summary.overall_outcome ?? "—"}
                        </Badge>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex items-center justify-between">
            <span className="text-sm">
              {selected.length} selected
            </span>
            <Button
              onClick={() => {
                // Navigate with selected IDs is not possible server-rendered; render
                // the comparison table below from the same selection instead.
              }}
              disabled={!canCompare}
            >
              Compare selected
            </Button>
          </div>
        </div>
      </Card>

      {canCompare && comparison && (
        <Card className="mt-6">
          <div className="px-6 py-4">
            <h2 className="text-lg font-semibold mb-4">Comparison</h2>
            <div className="overflow-x-auto">
              <table className="w-full text-sm border-collapse">
                <thead>
                  <tr>
                    <th className="text-left pb-3 w-64">Attribute</th>
                    {comparison.results.map((r) => (
                      <th key={r.id} className="text-center pb-3 font-mono text-xs">
                        Match {r.id.slice(0, 6)}…
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td className="pb-3 font-medium">Rank</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center">
                          #{r.rank}
                        </td>
                      )
                    )}
                  </tr>
                  <tr>
                    <td className="pb-3 font-medium">Score / 100</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center font-mono">
                          {r.ranking_score ? Number(r.ranking_score).toFixed(1) : "—"}
                        </td>
                      )
                    )}
                  </tr>
                  <tr>
                    <td className="pb-3 font-medium">Overall suitability</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center">
                          <Badge variant="neutral" className="text-[9px]">
                            {r.suitability_summary.overall_outcome ?? "—"}
                          </Badge>
                        </td>
                      )
                    )}
                  </tr>
                  <tr>
                    <td className="pb-3 font-medium">Delivered cost</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center">
                          {r.delivered_cost?.delivered_cost_total != null ? (
                            <>
                              {r.delivered_cost.currency} {money(r.delivered_cost.delivered_cost_total)}
                              <div className="text-[10px] text-circuit-secondary">
                                {r.delivered_cost.confidence}
                              </div>
                            </>
                          ) : (
                            "—"
                          )}
                        </td>
                      )
                    )}
                  </tr>
                  <tr>
                    <td className="pb-3 font-medium">Distance (straight-line)</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center font-mono">
                          {r.distance_estimate?.distance_km != null
                            ? r.distance_estimate.distance_km + " km"
                            : "—"}
                        </td>
                      )
                    )}
                  </tr>
                  <tr>
                    <td className="pb-3 font-medium">Mandatory evidence access</td>
                    {comparison.results.map(
                      (r) => (
                        <td key={r.id} className="pb-3 text-center">
                          {r.evidence_inspector.some(
                            (e) => e.access_status === "INACCESSIBLE" || e.access_status === "INVALID"
                          ) ? (
                            <span className="text-circuit-error text-xs">Not fully accessible</span>
                          ) : (
                            <span className="text-circuit-success text-xs">Accessible</span>
                          )}
                        </td>
                      )
                    )}
                  </tr>
                </tbody>
              </table>
            </div>
            <p className="mt-3 text-xs text-circuit-secondary">
              Compared attributes: {comparison.compared_attributes.join(", ")}. Straight-line
              distances are PostGIS great-circle distances, not freight route distances.
            </p>
          </div>
        </Card>
      )}

      {compareError && <ErrorState message={compareError.message} />}
    </PageContainer>
  );
}
