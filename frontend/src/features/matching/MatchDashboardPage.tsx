"use client";

import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { AlertTriangle, ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { Input } from "@/components/ui/Input";
import { Select } from "@/components/ui/Select";
import { Badge } from "@/components/ui/Badge";
import { PageContainer } from "@/components/layout/PageContainer";
import { PageHeader } from "@/components/layout/PageHeader";
import { Breadcrumbs } from "@/components/layout/Breadcrumbs";
import { EmptyState } from "@/components/common/EmptyState";
import { ErrorState } from "@/components/common/ErrorState";
import { LoadingState } from "@/components/common/LoadingState";
import { useMatchingRuns, useRunMatch, useReEvaluationCheck, useReEvaluate } from "@/hooks/useMatching";
import type { MatchRunCreate, MatchPerspective } from "@/types/matching";

const PERSPECTIVES: { value: MatchPerspective; label: string }[] = [
  { value: "BUYER", label: "Buyer — match my demand against published supply" },
  { value: "SELLER", label: "Seller — match my supply against published demand" },
];

export function MatchDashboardPage() {
  const navigate = useNavigate();
  const [perspective, setPerspective] = useState<MatchPerspective>("BUYER");
  const [listingId, setListingId] = useState("");
  const [maxDistanceKm, setMaxDistanceKm] = useState("");
  const [useInlineAssumptions, setUseInlineAssumptions] = useState(false);
  const [currency, setCurrency] = useState("INR");
  const [freight, setFreight] = useState("2.0000");
  const [handling, setHandling] = useState("120.00");
  const [tax, setTax] = useState("5.00");
  const [contribution, setContribution] = useState("25.00");
  const [creating, setCreating] = useState(false);

  const {
    data: runs,
    isPending: runsPending,
    error: runsError,
  } = useMatchingRuns({ limit: 25 });
  const runMatch = useRunMatch();
  const { data: staleCheck, isPending: checkPending } = useReEvaluationCheck();
  const reEvaluate = useReEvaluate();

  const staleRuns = (staleCheck ?? []).filter((item) => item.is_stale);

  const handleCreate = (event: React.FormEvent) => {
    event.preventDefault();
    const payload: MatchRunCreate = {
      perspective,
      ...(perspective === "BUYER"
        ? { demand_listing_id: listingId || undefined }
        : { supply_listing_id: listingId || undefined }),
      ...(maxDistanceKm ? { max_distance_km: Number(maxDistanceKm) } : {}),
    };
    if (useInlineAssumptions) {
      payload.cost_assumptions = {
        currency,
        freight_rate_per_tonne_km: freight,
        handling_cost_per_tonne: handling,
        tax_rate_percent: tax,
        supplier_contribution_per_tonne: contribution,
        supplier_contribution_confirmed: false,
      };
    }
    setCreating(true);
    runMatch.mutate(payload, {
      onSuccess: (run) => {
        setCreating(false);
        navigate(`/matches/runs/${run.id}`);
      },
      onError: () => setCreating(false),
    });
  };

  const statusBadge = (status: string) => {
    const variant =
      status === "COMPLETED"
        ? "success"
        : status === "INVALIDATED"
          ? "error"
          : "neutral";
    return <Badge variant={variant}>{status}</Badge>;
  };

  return (
    <PageContainer>
      <PageHeader
        title="Matching Dashboard"
        accent="amber"
        description="Deterministic, explainable supply-demand matching for industrial materials"
      />
      <Breadcrumbs />

      <Card className="mt-6">
        <div className="px-6 py-4">
          <h2 className="text-lg font-semibold mb-4">Run a new match</h2>
          <form onSubmit={handleCreate} className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <Select
              value={perspective}
              onValueChange={(value: string) => setPerspective(value as MatchPerspective)}
            >
              {PERSPECTIVES.map((p) => (
                <Select.Option key={p.value} value={p.value}>
                  {p.label}
                </Select.Option>
              ))}
            </Select>
            <Input
              label={
                perspective === "BUYER"
                  ? "Demand listing ID (your listing)"
                  : "Supply listing ID (your listing)"
              }
              placeholder="Listing ID"
              value={listingId}
              onChange={(e) => setListingId(e.target.value)}
            />
            <Input
              label="Max straight-line distance (km, optional)"
              type="number"
              placeholder="e.g. 500"
              value={maxDistanceKm}
              onChange={(e) => setMaxDistanceKm(e.target.value)}
            />
            <div className="flex items-end">
              <Button
                type="submit"
                disabled={creating || !listingId}
                isLoading={creating}
              >
                {creating ? "Running match…" : "Run deterministic match"}
              </Button>
            </div>
          </form>

          {useInlineAssumptions && (
            <div className="mt-4 p-4 border border-circuit-border rounded-lg bg-circuit-surface">
              <h3 className="text-sm font-semibold mb-3">Delivered-cost assumptions</h3>
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
                <Input
                  label="Currency"
                  value={currency}
                  onChange={(e) => setCurrency(e.target.value.toUpperCase())}
                />
                <Input
                  label="Freight (per tonne-km)"
                  value={freight}
                  onChange={(e) => setFreight(e.target.value)}
                />
                <Input
                  label="Handling (per tonne)"
                  value={handling}
                  onChange={(e) => setHandling(e.target.value)}
                />
                <Input
                  label="Tax rate (%)"
                  value={tax}
                  onChange={(e) => setTax(e.target.value)}
                />
                <Input
                  label="Supplier contribution (per tonne)"
                  value={contribution}
                  onChange={(e) => setContribution(e.target.value)}
                />
              </div>
              <p className="text-xs text-circuit-secondary mt-2">
                Assumptions are supplied explicitly — no freight or tax rates are
                hardcoded by the engine.
              </p>
            </div>
          )}

          <div className="mt-4 flex items-center gap-2">
            <input
              id="use-inline-assumptions"
              type="checkbox"
              checked={useInlineAssumptions}
              onChange={(e) => setUseInlineAssumptions(e.target.checked)}
            />
            <label htmlFor="use-inline-assumptions" className="text-sm">
              Provide explicit cost-assumption values (otherwise cost components
              are reported as unestimated)
            </label>
          </div>
        </div>
      </Card>

      <div className="mt-6 grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="lg:col-span-2">
          <div className="px-6 py-4">
            <h2 className="text-lg font-semibold mb-2 flex items-center gap-2">
              <ShieldAlert className="h-5 w-5" /> Recent match runs
            </h2>
            {runsPending ? (
              <LoadingState />
            ) : runsError ? (
              <ErrorState message={runsError.message} />
            ) : runs && runs.length === 0 ? (
              <EmptyState
                title="No match runs yet"
                description="Run your first match from the form above."
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-sm">
                  <thead>
                    <tr>
                      <th className="text-left pb-2">ID</th>
                      <th className="text-left pb-2">Perspective</th>
                      <th className="text-left pb-2">Status</th>
                      <th className="text-center pb-2">Candidates</th>
                      <th className="text-center pb-2">Eligible</th>
                      <th className="text-center pb-2">Config</th>
                      <th className="text-left pb-2">Created</th>
                    </tr>
                  </thead>
                  <tbody>
                    {runs.map((run) => (
                      <tr
                        key={run.id}
                        onClick={() => navigate(`/matches/runs/${run.id}`)}
                        className="cursor-pointer hover:bg-circuit-surface/50 transition-colors"
                      >
                        <td className="pb-2 font-mono text-xs">{run.id.slice(0, 8)}…</td>
                        <td className="pb-2 text-capitalize">{run.perspective}</td>
                        <td className="pb-2">{statusBadge(run.status)}</td>
                        <td className="pb-2 text-center">{run.candidates_evaluated}</td>
                        <td className="pb-2 text-center">{run.eligible_count}</td>
                        <td className="pb-2 text-xs">{run.scoring_config_version}</td>
                        <td className="pb-2 text-xs text-circuit-secondary">
                          {new Date(run.created_at).toLocaleString()}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </Card>

        <Card>
          <div className="px-6 py-4">
            <h2 className="text-lg font-semibold mb-2 flex items-center gap-2">
              <AlertTriangle className="h-5 w-5" /> Re-evaluation check
            </h2>
            <p className="text-sm text-circuit-secondary mb-4">
              Runs are flagged stale when evidence, listings, requirements, or cost
              assumptions changed since the run was generated. Stale runs must be
              re-evaluated before being relied upon.
            </p>
            {checkPending ? (
              <LoadingState />
            ) : staleCheck === undefined ? (
              <EmptyState
                title="Unable to load re-evaluation status"
                description="Could not determine which runs are stale."
              />
            ) : staleRuns.length === 0 ? (
              <div className="p-4 border border-circuit-border rounded-lg bg-green-50/50">
                <p className="text-sm">No stale runs — all results are current.</p>
              </div>
            ) : (
              <>
                <p className="text-sm mb-3">
                  {staleRuns.length} run{spluralize(staleRuns.length)} requires re-evaluation:
                </p>
                <ul className="mb-4 text-sm space-y-2">
                  {staleRuns.map((item) => (
                    <li key={item.run_id} className="flex items-center justify-between">
                      <span className="font-mono">{item.run_id.slice(0, 8)}…</span>
                      <span className="text-xs text-circuit-warning">
                        {item.reasons[0] ?? "Inputs changed"}
                      </span>
                    </li>
                  ))}
                </ul>
                <Button
                  onClick={() => {
                    reEvaluate.mutate(undefined, {
                      onSuccess: () => {
                        // Queries invalidated inside the hook.
                      },
                    });
                  }}
                  disabled={reEvaluate.isPending}
                  isLoading={reEvaluate.isPending}
                >
                  {reEvaluate.isPending ? "Re-evaluating…" : "Re-evaluate stale runs"}
                </Button>
              </>
            )}
          </div>
        </Card>
      </div>
    </PageContainer>
  );
}

function spluralize(n: number) {
  return n === 1 ? "" : "s";
}
