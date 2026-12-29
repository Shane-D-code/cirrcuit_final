"use client";

import { useParams } from "react-router-dom";
import { FileText, ShieldCheck, Truck, Wallet } from "lucide-react";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useMatchingResult, useDecisions, useDecideOnMatch } from "@/hooks/useMatching";
import type { MatchDecisionType } from "@/types/matching";

const STATUS_TONES: Record<string, "neutral" | "green" | "indigo" | "error" | "muted"> = {
  ELIGIBLE: "green",
  INELIGIBLE: "error",
  REVIEW_REQUIRED: "indigo",
};

function money(value: string | null) {
  if (value == null) return "—";
  return Number(value).toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function MatchDetailsPage() {
  const { resultId } = useParams<{ resultId: string }>();

  const {
    data: result,
    isPending,
    error,
  } = useMatchingResult(resultId ?? "");
  const { data: decisions, isPending: decisionsPending } = useDecisions(resultId ?? "");
  const decide = useDecideOnMatch();

  if (isPending || decisionsPending) return <LoadingState />;
  if (error) return <ErrorState message={error.message} />;
  if (!result)
    return (
      <EmptyState
        title="Match result not found"
        description="The requested match result does not exist."
      />
    );

  const suitability = result.suitability_summary;
  const cost = result.delivered_cost;
  const distance = result.distance_estimate;

  const handleDecide = (decision: MatchDecisionType) => {
    decide.mutate({ resultId: result.id, payload: { decision } });
  };

  return (<>
    <PageContainer>
      <PageHeader
        title="Match details"
        description={
          result.eligibility_status === "ELIGIBLE"
            ? "Eligible match — technically valid and commercially ranked"
            : `Not eligible: ${result.eligibility_status.replace(/_/g, " ").toLowerCase()}`
        }
      />
      <Breadcrumbs />

      <div className="mb-6 flex flex-col sm:flex-row sm:items-start justify-between gap-3">
        <Badge variant={STATUS_TONES[result.eligibility_status]}>
          {result.eligibility_status.replace(/_/g, " ").toUpperCase()}
        </Badge>
        {result.rank != null && (
          <Badge variant="neutral">Rank #{result.rank}</Badge>
        )}
        {result.ranking_score && (
          <Badge variant="indigo">
            Score {Number(result.ranking_score).toFixed(1)} / 100
          </Badge>
        )}
      </div>

      {/* Why this match / reasons */}
      <Card className="mt-6">
        <div className="px-6 py-4">
          <h3 className="text-lg font-semibold mb-4">Why this match</h3>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-circuit-text">Positive reasons</h4>
              <ul className="space-y-2 text-sm">
                {result.positive_reasons.map((reason, i) => (
                  <li key={i} className="flex items-start gap-2 text-circuit-secondary">
                    <span className="text-circuit-green mt-0.5">✓</span>
                    {reason}
                  </li>
                ))}
                {result.positive_reasons.length === 0 && (
                  <p className="text-sm text-circuit-secondary">None recorded.</p>
                )}
              </ul>
            </div>
            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-circuit-text">Negative reasons</h4>
              <ul className="space-y-2 text-sm">
                {result.negative_reasons.map((reason, i) => (
                  <li key={i} className="flex items-start gap-2 text-circuit-secondary">
                    <span className="text-circuit-error mt-0.5">✗</span>
                    {reason}
                  </li>
                ))}
                {result.negative_reasons.length === 0 && (
                  <p className="text-sm text-circuit-secondary">None recorded.</p>
                )}
              </ul>
            </div>
            <div className="space-y-3">
              <h4 className="text-sm font-semibold text-circuit-text">Missing information</h4>
              <ul className="space-y-2 text-sm">
                {result.missing_information.map((reason, i) => (
                  <li key={i} className="flex items-start gap-2 text-circuit-secondary">
                    <span className="text-circuit-warning mt-0.5">!</span>
                    {reason}
                  </li>
                ))}
                {result.missing_information.length === 0 && (
                  <p className="text-sm text-circuit-secondary">None recorded.</p>
                )}
              </ul>
            </div>
          </div>
        </div>
      </Card>

      {/* Suitability */}
      <Card className="mt-6">
        <div className="px-6 py-4">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <ShieldCheck className="h-5 w-5" /> Technical suitability
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Overall outcome
              </div>
              <div className="font-mono text-lg">{suitability.overall_outcome ?? "—"}</div>
            </div>
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Overall score
              </div>
              <div className="font-mono text-lg">
                {suitability.overall_score != null ? suitability.overall_score.toFixed(1) : "—"}
              </div>
            </div>
            <div className="p-3 border border-circuit-border/50 rounded-lg">
              <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                Assessment version
              </div>
              <div className="font-mono text-xs truncate">
                {suitability.assessment_version ?? "—"}
              </div>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left pb-2">Requirement</th>
                  <th className="text-left pb-2">Mandatory</th>
                  <th className="text-left pb-2">Outcome</th>
                  <th className="text-left pb-2">Observed value</th>
                  <th className="text-left pb-2">Comparability</th>
                  <th className="text-left pb-2">Rationale</th>
                </tr>
              </thead>
              <tbody>
                {suitability.requirements.map((req) => (
                  <tr key={req.requirement_id} className="border-b border-circuit-border/50">
                    <td className="pb-2">{req.preferred_name ?? req.requirement_id}</td>
                    <td className="pb-2">
                      <Badge variant="neutral" className="text-[9px]">
                        {req.is_mandatory ? "Mandatory" : "Optional"}
                      </Badge>
                    </td>
                    <td className="pb-3">
                      <Badge variant={req.outcome === "SATISFIED" ? "success" : "error"}>
                        {req.outcome}
                      </Badge>
                    </td>
                    <td className="pb-2 text-xs font-mono">
                      {req.measured_value != null ? `${req.measured_value} ${req.measured_unit ?? ""}` : "—"}
                    </td>
                    <td className="pb-2 text-xs">{req.comparability_grade ?? "—"}</td>
                    <td className="pb-2 text-xs text-circuit-secondary">{req.rationale}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {suitability.demand_property_requirements.length > 0 && (
            <div className="mt-4">
              <h4 className="text-sm font-semibold mb-2">Buyer-specific property requirements</h4>
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      <th className="text-left pb-2">Property</th>
                      <th className="text-left pb-2">Mandatory</th>
                      <th className="text-left pb-2">Outcome</th>
                      <th className="text-left pb-2">Observed value</th>
                      <th className="text-left pb-2">Rationale</th>
                    </tr>
                  </thead>
                  <tbody>
                    {suitability.demand_property_requirements.map((req) => (
                      <tr key={req.index} className="border-b border-circuit-border/50">
                        <td className="pb-2">{req.property ?? `Property #${req.index}`}</td>
                        <td className="pb-2">
                          <Badge variant="neutral" className="text-[9px]">
                            {req.is_mandatory ? "Mandatory" : "Optional"}
                          </Badge>
                        </td>
                        <td className="pb-3">
                          <Badge variant={req.outcome === "SATISFIED" ? "success" : "error"}>
                            {req.outcome}
                          </Badge>
                        </td>
                        <td className="pb-2 text-xs font-mono">
                          {req.measured_value != null ? `${req.measured_value} ${req.measured_unit ?? ""}` : "—"}
                        </td>
                        <td className="pb-2 text-xs text-circuit-secondary">{req.rationale}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      </Card>

      {/* Delivered cost */}
      <Card className="mt-6">
        <div className="px-6 py-4">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <Wallet className="h-5 w-5" /> Delivered cost breakdown
          </h3>
          {cost ? (
            <>
              <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-4">
                <div className="p-3 border border-circuit-border/50 rounded-lg">
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Material cost
                  </div>
                  <div className="font-mono text-lg">{cost.currency} {money(cost.material_cost)}</div>
                  <div className="text-[10px] text-circuit-secondary">
                    {cost.component_status.material_cost}
                  </div>
                </div>
                <div className="p-3 border border-circuit-border/50 rounded-lg">
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Freight
                  </div>
                  <div className="font-mono text-lg">{cost.currency} {money(cost.freight)}</div>
                  <div className="text-[10px] text-circuit-secondary">{cost.component_status.freight}</div>
                </div>
                <div className="p-3 border border-circuit-border/50 rounded-lg">
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Handling
                  </div>
                  <div className="font-mono text-lg">{cost.currency} {money(cost.handling)}</div>
                  <div className="text-[10px] text-circuit-secondary">{cost.component_status.handling}</div>
                </div>
                <div className="p-3 border border-circuit-border/50 rounded-lg">
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Delivered total
                  </div>
                  <div className="font-mono text-lg">{cost.currency} {money(cost.delivered_cost_total)}</div>
                  <div className="text-[10px] text-circuit-secondary">{cost.status}</div>
                </div>
              </div>
              <div className="p-3 border border-circuit-border/50 rounded-lg mb-4">
                <div className="text-[10px] text-circuit-secondary uppercase tracking-wider mb-1">
                  Taxes &amp; supplier contribution
                </div>
                <div className="grid grid-cols-4 gap-4 text-xs font-mono">
                  <div>Taxes: {cost.currency} {money(cost.taxes)}</div>
                  <div>Contribution: {cost.currency} {money(cost.supplier_contribution)}</div>
                  <div>Confidence: {cost.confidence}</div>
                  <div>Formula: {cost.formula}</div>
                </div>
                <p className="text-xs text-circuit-secondary mt-2">
                  Estimated freight uses straight-line distance — not a freight route
                  distance. Components marked ESTIMATED are not confirmed prices.
                </p>
              </div>
            </>
          ) : (
            <div className="p-4 border border-circuit-border/50 rounded-lg bg-circuit-surface/30">
              <p className="text-sm text-circuit-secondary">
                Delivered cost could not be estimated (missing price, distance, or
                cost assumptions).
              </p>
            </div>
          )}
        </div>
      </Card>

      {/* Distance */}
      {distance && (
        <Card className="mt-6">
          <div className="px-6 py-4">
            <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
              <Truck className="h-5 w-5" /> Distance estimate
            </h3>
            <div className="p-4 border border-circuit-border/50 rounded-lg bg-circuit-surface/30">
              <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-sm">
                <div>
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Straight-line distance
                  </div>
                  <div className="font-mono">{distance.distance_km ?? "—"} km</div>
                </div>
                <div>
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Road distance
                  </div>
                  <div className="font-mono text-circuit-secondary">Not available</div>
                </div>
                <div>
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Travel time
                  </div>
                  <div className="font-mono text-circuit-secondary">Not available</div>
                </div>
                <div>
                  <div className="text-[10px] text-circuit-secondary uppercase tracking-wider">
                    Method
                  </div>
                  <div className="font-mono text-xs">{distance.method}</div>
                </div>
              </div>
              <p className="text-xs text-circuit-secondary mt-3">
                {distance.label}
              </p>
            </div>
          </div>
        </Card>
      )}

      {/* Evidence inspector */}
      <Card className="mt-6">
        <div className="px-6 py-4">
          <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
            <FileText className="h-5 w-5" /> Evidence inspector
          </h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr>
                  <th className="text-left pb-2">Source</th>
                  <th className="text-left pb-2">Access</th>
                  <th className="text-left pb-2">Document</th>
                  <th className="text-left pb-2">Record</th>
                  <th className="text-left pb-2">Detail</th>
                </tr>
              </thead>
              <tbody>
                {result.evidence_inspector.map((entry, i) => (
                  <tr key={i} className="border-b border-circuit-border/50">
                    <td className="pb-2 text-xs font-mono">{entry.source}</td>
                    <td className="pb-2">
                      <Badge variant="neutral" className="text-[9px]">
                        {entry.access_status}
                      </Badge>
                    </td>
                    <td className="pb-2 text-xs font-mono">
                      {entry.document_id ?? "—"}
                    </td>
                    <td className="pb-2 text-xs font-mono">
                      {entry.evidence_record_id ?? "—"}
                    </td>
                    <td className="pb-2 text-xs text-circuit-secondary">
                      {entry.source_text ? entry.source_text.slice(0, 120) : "—"}
                    </td>
                  </tr>
                ))}
                {result.evidence_inspector.length === 0 && (
                  <tr>
                    <td colSpan={5} className="pb-4 text-sm text-circuit-secondary">
                      No evidence entries recorded for this match.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </Card>

      {/* Decisions */}
      <Card className="mt-6">
        <div className="px-6 py-4">
          <h3 className="text-lg font-semibold mb-4">Decisions</h3>
          <div className="flex items-center gap-3">
            <Button
              onClick={() => handleDecide("SAVED")}
              disabled={result.current_decision === "SAVED" || decide.isPending}
              isLoading={decide.isPending && result.current_decision !== "SAVED"}
            >
              Save match
            </Button>
            <Button
              onClick={() => handleDecide("DISMISSED")}
              disabled={result.current_decision === "DISMISSED" || decide.isPending}
              variant="outline"
              isLoading={decide.isPending && result.current_decision !== "DISMISSED"}
            >
              Dismiss match
            </Button>
            <Button
              onClick={() => handleDecide("QUOTE_REQUESTED")}
              disabled={result.current_decision === "QUOTE_REQUESTED" || decide.isPending}
              variant="outline"
              isLoading={decide.isPending && result.current_decision !== "QUOTE_REQUESTED"}
            >
              Request quote
            </Button>
            <span className="ml-auto text-sm text-circuit-secondary">
              Current: {result.current_decision ?? "—"}
            </span>
          </div>
          <div className="mt-4">
            <h4 className="text-sm font-semibold mb-2">Decision history</h4>
            {decisions?.length ? (
              <ul className="space-y-2 text-sm">
                {decisions.map((d) => (
                  <li key={d.id} className="flex items-center justify-between">
                    <span>{d.decision}</span>
                    <span className="text-xs text-circuit-secondary font-mono">
                      {new Date(d.created_at).toLocaleString()}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-circuit-secondary">No decisions recorded yet.</p>
            )}
          </div>
        </div>
      </Card>

      <div className="mt-6 text-xs text-circuit-secondary">
        Generated {new Date(result.generated_at).toLocaleString()} ·
        Run: {result.match_run_id.slice(0, 8)}… ·
        Assessment version: {suitability.assessment_version ?? "—"}
      </div>
    </PageContainer>
  </>
  );
}
