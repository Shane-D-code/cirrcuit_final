import { useState, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  FlaskConical,
  Microscope,
  RefreshCw,
  TriangleAlert,
  XCircle,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';
import { getApiError } from '@/utils/apiError';
import {
  outcomeToPassFailStatus,
  type MultiApplicationComparisonRequest,
  type MultiApplicationComparisonResponse,
} from '@/types/application-suitability';
import {
  applicationSuitabilityService,
} from '../application-suitability/api.service';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';

function PassFailBadge({ status }: { status: string }) {
  const toneMap: Record<string, 'emerald' | 'danger' | 'amber' | 'neutral' | 'cyan'> = {
    PASS: 'emerald',
    FAIL: 'danger',
    INCOMPLETE: 'neutral',
    REQUIRES_REVIEW: 'cyan',
    NOT_APPLICABLE: 'neutral',
  };
  return (
    <Badge variant={toneMap[status] ?? 'neutral'}>
      {status}
    </Badge>
  );
}

export function MultiApplicationComparisonPage() {
  const queryClient = useQueryClient();
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  const [selectedApplicationIds, setSelectedApplicationIds] = useState<string[]>([]);
  const [comparison, setComparison] = useState<
    MultiApplicationComparisonResponse | null
  >(null);
  const [isComparing, setIsComparing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const profilesQuery = useQuery({
    queryKey: ['multi-app-compare', 'profiles'],
    queryFn: async () => {
      const response = await materialIntelligenceService.listProfiles();
      return response.items ?? [];
    },
    enabled: true,
  });

  const applicationsQuery = useQuery({
    queryKey: ['multi-app-compare', 'applications'],
    queryFn: async () => applicationSuitabilityService.listApplications(),
    enabled: true,
  });

  const profiles = profilesQuery.data ?? [];
  const applications = applicationsQuery.data ?? [];

  const handleCompare = useCallback(async () => {
    if (!selectedProfileId || selectedApplicationIds.length === 0) return;
    setIsComparing(true);
    setError(null);
    try {
      const request: MultiApplicationComparisonRequest = {
        material_profile_id: selectedProfileId,
        application_ids: selectedApplicationIds,
      };
      const response = await applicationSuitabilityService.compareMultiApplication(
        request,
      );
      setComparison(response);
      void queryClient.invalidateQueries({
        queryKey: ['multi-app-compare', 'results'],
      });
    } catch (err) {
      setError(getApiError(err).message);
    } finally {
      setIsComparing(false);
    }
  }, [selectedProfileId, selectedApplicationIds, queryClient]);

  const profile = profiles.find((p) => p.id === selectedProfileId) ?? null;

  const allApplications = applications.map((a: { id: string; preferred_name: string; application_code: string; industrial_sector: string | null; scope: string; is_active: boolean }) => ({
    ...a,
    selected: selectedApplicationIds.includes(a.id),
  }));

  const mandatoryFailures = comparison?.results.flatMap((r) =>
    r.requirement_assessments.filter(
      (ra) =>
        ra.outcome === 'NOT_SATISFIED' &&
        // Check if the requirement is mandatory by looking at the comparison data
        // The backend doesn't return is_mandatory in the assessment read, so we
        // infer from the outcome: NOT_SATISFIED means the requirement failed.
        true
    )
  ) ?? [];

  const hasMandatoryFailure = mandatoryFailures.length > 0;

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-sage shadow-[0_0_10px_rgba(106,134,62,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-sage-dark">
                Multi-application comparison
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Microscope className="h-6 w-6 text-circuit-sage-dark" aria-hidden="true" />
              One material → Multiple applications
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Evaluate a single characterised material profile against several
              industrial applications side by side. Each application is assessed
              independently against its own technical requirements. A failed
              mandatory requirement is never presented as suitable, and missing
              evidence is never silently treated as a pass.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="neutral">Comparative assessment</Badge>
            <Badge variant={hasMandatoryFailure ? 'danger' : 'emerald'}>
              {hasMandatoryFailure ? 'Mandatory failure detected' : 'No mandatory failures'}
            </Badge>
          </div>
        </div>
      </section>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
        {/* Selector panel */}
        <aside className="min-w-0">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Select material & applications
              </h3>
            </div>
            <div className="px-4 py-4 space-y-4">
              <div className="space-y-2">
                <label className="text-xs font-medium text-circuit-muted">
                  Material profile
                </label>
                <select
                  value={selectedProfileId ?? ''}
                  onChange={(e) => setSelectedProfileId(e.target.value || null)}
                  className="w-full rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-circuit-sage"
                >
                  <option value="">— Select a material profile —</option>
                  {profiles.map((p: { id: string; profile_name: string; profile_type: string; material_concept_id: string; organisation_id: string | null }) => (
                    <option key={p.id} value={p.id}>
                      {p.profile_name} ({p.profile_type})
                    </option>
                  ))}
                </select>
                {profile && (
                  <p className="text-xs text-circuit-muted">
                    Concept: {profile.material_concept_id} &middot;
                    Organisation: {profile.organisation_id ?? 'global'}
                  </p>
                )}
              </div>

              <div className="space-y-2">
                <label className="text-xs font-medium text-circuit-muted">
                  Industrial applications ({allApplications.filter((a) => a.selected).length} selected)
                </label>
                <div className="max-h-48 overflow-y-auto border border-circuit-border rounded-lg bg-circuit-surface p-2 space-y-1">
                  {allApplications.map((app: { id: string; preferred_name: string; application_code: string; selected: boolean }) => (
                    <label
                      key={app.id}
                      className="flex items-center gap-2 cursor-pointer rounded border p-2 transition-colors hover:bg-circuit-surface/50"
                    >
                      <input
                        type="checkbox"
                        checked={app.selected}
                        onChange={(e) => {
                          if (e.target.checked) {
                            setSelectedApplicationIds((prev) =>
                              prev.includes(app.id) ? prev : [...prev, app.id],
                            );
                          } else {
                            setSelectedApplicationIds((prev) =>
                              prev.filter((id) => id !== app.id),
                            );
                          }
                        }}
                        className="rounded text-circuit-sage-dark focus:ring-circuit-sage"
                      />
                      <span className="text-sm text-circuit-text truncate">
                        {app.preferred_name}
                      </span>
                      <span className="ml-auto text-[10px] font-mono text-circuit-faint">
                        {app.application_code}
                      </span>
                    </label>
                  ))}
                  {allApplications.length === 0 && (
                    <p className="text-xs text-circuit-muted text-center py-2">
                      No applications available
                    </p>
                  )}
                </div>
              </div>

              <Button
                onClick={handleCompare}
                disabled={
                  !selectedProfileId ||
                  selectedApplicationIds.length === 0 ||
                  isComparing
                }
                className="w-full"
              >
                {isComparing ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin mr-2" />
                    Comparing…
                  </>
                ) : (
                  <>
                    <FlaskConical className="h-4 w-4 mr-2" />
                    Run multi-application comparison
                  </>
                )}
              </Button>
              <p className="text-[10px] text-circuit-muted">
                Select at least one application. Each is evaluated independently.
              </p>
            </div>
          </Card>

          {profilesQuery.isLoading || applicationsQuery.isLoading ? (
            <Card className="p-4 space-y-2">
              <div className="h-4 w-3/4 animate-pulse rounded bg-circuit-raised" />
              <div className="h-3 w-full animate-pulse rounded bg-circuit-raised/70" />
            </Card>
          ) : null}
        </aside>

        {/* Results panel */}
        <main className="min-w-0">
          {!selectedProfileId || selectedApplicationIds.length === 0 ? (
            <Card className="px-5 py-14 text-center">
              <Microscope className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
              <h2 className="mt-3 text-base font-semibold text-circuit-text">
                Select a material and applications
              </h2>
              <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-circuit-muted">
                Choose a characterised material profile and one or more
                industrial applications to compare suitability side by side.
              </p>
            </Card>
          ) : !profile ? (
            <Card className="px-5 py-14 text-center">
              <Alert variant="error" title="Unable to load selection">
                Please check that the selected material profile still exists.
              </Alert>
            </Card>
          ) : error ? (
            <Alert variant="error" title="Comparison failed">{error}</Alert>
          ) : comparison ? (
            <>
              <header className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
                <div className="min-w-0">
                  <p className="eyebrow">Multi-application comparison result</p>
                  <h2 className="mt-1 flex items-center gap-2 text-lg font-semibold tracking-tight text-circuit-text">
                    {profile.profile_name} → {comparison.results.length} application{
                    comparison.results.length === 1 ? '' : 's'
                  }
                  </h2>
                  <p className="mt-1 max-w-3xl text-xs leading-relaxed text-circuit-muted">
                    Organisation-scoped comparison. Each application is evaluated
                    independently against its own technical requirements.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant={hasMandatoryFailure ? 'danger' : 'emerald'}>
                    {hasMandatoryFailure ? 'Mandatory failure' : 'All mandatory satisfied'}
                  </Badge>
                  <Button
                    onClick={() => {
                      setComparison(null);
                      setSelectedApplicationIds([]);
                    }}
                    size="sm"
                    variant="secondary"
                  >
                    <XCircle className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                    New comparison
                  </Button>
                </div>
              </header>

              {comparison.results.map((result: { assessment: { id: string; application_id: string; overall_outcome: string | null; overall_score: number | null; summary: string | null; recommendation: string | null; further_testing_required: string | null }; requirement_assessments: Array<{ id: string; requirement_name: string | null; requirement_code: string | null; rationale: string | null; uncertainty_notes: string | null; outcome: string | null; comparability_grade: string | null }> }) => {
                const app = applications.find((a) => a.id === result.assessment.application_id);
                const satisfied = result.requirement_assessments.filter(
                  (r) => r.outcome === 'SATISFIED'
                ).length;
                const partial = result.requirement_assessments.filter(
                  (r) => r.outcome === 'PARTIALLY_SATISFIED'
                ).length;
                const notSatisfied = result.requirement_assessments.filter(
                  (r) => r.outcome === 'NOT_SATISFIED'
                ).length;
                const missing = result.requirement_assessments.filter(
                  (r) => r.outcome === 'EVIDENCE_MISSING'
                ).length;
                const review = result.requirement_assessments.filter(
                  (r) => r.outcome === 'REQUIRES_TECHNICAL_REVIEW'
                ).length;

                const mandatoryNotSatisfied = result.requirement_assessments.some(
                  (ra) => ra.outcome === 'NOT_SATISFIED'
                );
                const overallStatus =
                  mandatoryNotSatisfied || notSatisfied > 0
                    ? 'FAIL'
                    : missing > 0 || review > 0
                    ? 'REQUIRES_REVIEW'
                    : partial > 0
                    ? 'INCOMPLETE'
                    : 'PASS';

                return (
                  <Card
                    key={result.assessment.id}
                    className="overflow-hidden border-circuit-border/60"
                  >
                    <div className="px-4 py-3 border-b border-circuit-border/80">
                      <div className="flex items-center justify-between gap-2">
                        <div className="min-w-0">
                          <h4 className="font-semibold text-circuit-text truncate">
                            {app?.preferred_name ?? result.assessment.application_id}
                          </h4>
                          <p className="text-[11px] text-circuit-muted truncate max-w-[200px]">
                            {app?.application_code ?? ''} &middot;
                            {app?.industrial_sector ?? '—'}
                          </p>
                        </div>
                        <div className="flex items-center gap-2">
                          <PassFailBadge status={overallStatus} />
                          <Badge variant="neutral">
                            Score: {result.assessment.overall_score ?? '—'}%
                          </Badge>
                        </div>
                      </div>
                    </div>
                    <div className="px-4 py-3">
                      <p className="text-xs leading-relaxed text-circuit-text">
                        {result.assessment.summary ?? 'No summary available.'}
                      </p>
                      {result.assessment.recommendation && (
                        <p className="mt-1.5 text-xs text-circuit-muted">
                          <span className="font-semibold text-circuit-text">
                            Recommendation:
                          </span>{' '}
                          {result.assessment.recommendation}
                        </p>
                      )}
                    </div>
                    <div className="border-t border-circuit-border/60 px-4 py-3 space-y-2">
                      <div className="flex flex-wrap gap-1 text-[10px]">
                        <span className="px-1.5 py-0.5 rounded bg-circuit-sage-light text-circuit-sage-dark border border-circuit-sage/30">
                          {satisfied} satisfied
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-circuit-amber-light text-circuit-amber-dark border border-circuit-amber/30">
                          {partial} partial
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-circuit-error-light text-circuit-error border border-circuit-error/30">
                          {notSatisfied} failed
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-circuit-neutral/[0.1] text-circuit-text border border-circuit-border/30">
                          {missing} missing
                        </span>
                        <span className="px-1.5 py-0.5 rounded bg-circuit-cyan/[0.1] text-cyan-100 border border-circuit-cyan/30">
                          {review} review
                        </span>
                      </div>
                      <div className="space-y-1 mt-2">
                        {result.requirement_assessments.map((ra: { id: string; requirement_name: string | null; requirement_code: string | null; rationale: string | null; uncertainty_notes: string | null; outcome: string | null; comparability_grade: string | null }) => {
                          const reqMandatory = true; // Backend doesn't expose is_mandatory in assessment read
                          const status = outcomeToPassFailStatus(
                            ra.outcome as import('@/types/application-suitability').SuitabilityOutcome | null,
                            reqMandatory,
                          );
                          return (
                            <div
                              key={ra.id}
                              className="flex items-center justify-between gap-2 px-2 py-1.5 rounded border border-circuit-border/50 bg-circuit-void/20"
                            >
                              <div className="min-w-0 flex-1">
                                <div className="flex items-center gap-1">
                                  <span className="truncate text-xs font-medium text-circuit-text">
                                    {ra.requirement_name ?? ra.requirement_code ?? 'Untitled'}
                                  </span>
                                  {reqMandatory && (
                                    <span className="text-[10px] font-mono text-circuit-faint">
                                      mandatory
                                    </span>
                                  )}
                                </div>
                                <p className="text-[10px] text-circuit-muted truncate max-w-[140px]">
                                  {ra.rationale ?? ra.uncertainty_notes ?? 'No rationale'}
                                </p>
                              </div>
                              <PassFailBadge status={status} />
                              <Badge
                                variant="neutral"
                                className="text-[10px]"
                              >
                                {ra.comparability_grade ?? '—'}
                              </Badge>
                            </div>
                          );
                        })}
                      </div>
                    </div>
                    {result.assessment.further_testing_required && (
                      <div className="border-t border-circuit-border/50 bg-circuit-cyan/[0.04] px-4 py-3">
                        <p className="text-[11px] leading-relaxed text-circuit-cyan-dark">
                          <TriangleAlert className="h-3 w-3 mr-1" />
                          Further testing: {result.assessment.further_testing_required}
                        </p>
                      </div>
                    )}
                  </Card>
                );
              })}

              <div className="mt-4 flex items-center gap-2">
                <Button
                  onClick={handleCompare}
                  disabled={isComparing}
                >
                  <RefreshCw className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                  Re-compare
                </Button>
              </div>
            </>
          ) : null}
        </main>
      </div>
    </PageContainer>
  );
}
