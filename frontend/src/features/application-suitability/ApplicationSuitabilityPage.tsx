import { useState, useCallback } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ClipboardList,
  FileText,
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
  SUITABILITY_OUTCOME_LABELS,
  SUITABILITY_OUTCOME_TONES,
  COMPARABILITY_GRADE_LABELS,
  type SuitabilityAssessmentRequest,
  type MaterialApplicationSuitability,
  type ApplicationRequirementAssessment,
} from '@/types/application-suitability';
import {
  formatDateTime,
} from '@/features/material-intelligence/utils';
import {
  applicationSuitabilityService,
} from './api.service';
import { reportsService } from '@/features/reports/api.service';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';

function OutcomeBadge({ outcome }: { outcome: string | null }) {
  if (!outcome) return <span className="text-circuit-muted">—</span>;
  const tone =
    SUITABILITY_OUTCOME_TONES[outcome as keyof typeof SUITABILITY_OUTCOME_TONES] ??
    'neutral';
  const label =
    SUITABILITY_OUTCOME_LABELS[outcome as keyof typeof SUITABILITY_OUTCOME_LABELS] ??
    outcome.replace(/_/g, ' ');
  return (
    <Badge variant={tone}>
      {label}
    </Badge>
  );
}

function GradeBadge({ grade }: { grade: string | null }) {
  if (!grade) return <span className="text-circuit-faint text-xs">—</span>;
  const toneMap: Record<string, 'neutral' | 'emerald' | 'cyan' | 'amber' | 'danger'> = {
    DIRECT: 'emerald',
    AFTER_CONVERSION: 'cyan',
    CONDITIONAL: 'amber',
    INCOMPARABLE: 'danger',
    UNKNOWN: 'neutral',
  };
  const tone = toneMap[grade] ?? 'neutral';
  return (
    <Badge variant={tone}>
      {COMPARABILITY_GRADE_LABELS[grade as keyof typeof COMPARABILITY_GRADE_LABELS] ?? grade}
    </Badge>
  );
}

export function ApplicationSuitabilityPage() {
  const queryClient = useQueryClient();
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  const [selectedApplicationId, setSelectedApplicationId] = useState<string | null>(null);
  const [assessment, setAssessment] = useState<MaterialApplicationSuitability | null>(null);
  const [requirementAssessments, setRequirementAssessments] = useState<
    ApplicationRequirementAssessment[]
  >([]);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [reportError, setReportError] = useState<string | null>(null);
  const [isGeneratingReport, setIsGeneratingReport] = useState(false);

  const profilesQuery = useQuery({
    queryKey: ['application-suitability', 'profiles'],
    queryFn: () => materialIntelligenceService.listProfiles(),
    enabled: true,
  });

  const applicationsQuery = useQuery({
    queryKey: ['application-suitability', 'applications'],
    queryFn: () => applicationSuitabilityService.listApplications(),
    enabled: true,
  });

  const profiles = profilesQuery.data?.items ?? [];
  const applications = applicationsQuery.data ?? [];

  const handleEvaluate = useCallback(async () => {
    if (!selectedProfileId || !selectedApplicationId) return;
    setIsEvaluating(true);
    try {
      const request: SuitabilityAssessmentRequest = {
        material_profile_id: selectedProfileId,
        application_id: selectedApplicationId,
      };
      const response = await applicationSuitabilityService.evaluateSuitability(request);
      setAssessment(response.assessment);
      setRequirementAssessments(response.requirement_assessments);
      void queryClient.invalidateQueries({
        queryKey: ['application-suitability', 'assessments'],
      });
    } catch (error) {
      console.error('Suitability evaluation failed', error);
    } finally {
      setIsEvaluating(false);
    }
  }, [selectedProfileId, selectedApplicationId, queryClient]);

  const handleGenerateReport = useCallback(async () => {
    if (!selectedProfileId || !selectedApplicationId) return;
    setReportError(null);
    setIsGeneratingReport(true);
    try {
      await reportsService.generateReport({
        material_profile_id: selectedProfileId,
        application_id: selectedApplicationId,
      });
      void queryClient.invalidateQueries({
        queryKey: ['reports', 'list'],
      });
    } catch (error) {
      setReportError(getApiError(error).message);
    } finally {
      setIsGeneratingReport(false);
    }
  }, [selectedProfileId, selectedApplicationId, queryClient]);

  const profile = profiles.find((p) => p.id === selectedProfileId) ?? null;
  const application = applications.find((a) => a.id === selectedApplicationId) ?? null;

  const satisfiedCount = requirementAssessments.filter(
    (r) => r.outcome === 'SATISFIED'
  ).length;
  const partialCount = requirementAssessments.filter(
    (r) => r.outcome === 'PARTIALLY_SATISFIED'
  ).length;
  const notSatisfiedCount = requirementAssessments.filter(
    (r) => r.outcome === 'NOT_SATISFIED'
  ).length;
  const missingCount = requirementAssessments.filter(
    (r) => r.outcome === 'EVIDENCE_MISSING'
  ).length;
  const reviewCount = requirementAssessments.filter(
    (r) => r.outcome === 'REQUIRES_TECHNICAL_REVIEW'
  ).length;

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30 [background-size:40px_40px]" />
        <div className="pointer-events-none absolute -right-24 -top-28 h-64 w-64 rounded-full bg-circuit-sage-light blur-3xl" />
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-sage shadow-[0_0_10px_rgba(106,134,62,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-sage-dark">
                Application suitability
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <FlaskConical className="h-6 w-6 text-circuit-sage-dark" aria-hidden="true" />
              Material → Application Suitability
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Select a material profile and an industrial application to run an
              evidence-based suitability assessment. The engine compares each
              application requirement against the profile's material observations,
              reports which requirements are satisfied, which fail, which evidence
              is missing, and what further testing is required. No scientific
              thresholds are invented and no automatic certification is issued.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="sage">Batch 03 · Prompt 03</Badge>
            <Badge variant="neutral">Evidence-based</Badge>
            <Badge variant="cyan">Deterministic</Badge>
          </div>
        </div>
      </section>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
        {/* Selector panel */}
        <aside className="min-w-0">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-muted">
                Select material & application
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
                  {profiles.map((p) => (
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
                  Industrial application
                </label>
                <select
                  value={selectedApplicationId ?? ''}
                  onChange={(e) => setSelectedApplicationId(e.target.value || null)}
                  className="w-full rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-circuit-sage"
                >
                  <option value="">— Select an application —</option>
                  {applications.map((a) => (
                    <option key={a.id} value={a.id}>
                      {a.preferred_name} ({a.application_code})
                    </option>
                  ))}
                </select>
                {application && (
                  <p className="text-xs text-circuit-muted">
                    Sector: {application.industrial_sector ?? '—'} &middot;
                    Scope: {application.scope}
                  </p>
                )}
              </div>

              <Button
                onClick={handleEvaluate}
                disabled={!selectedProfileId || !selectedApplicationId || isEvaluating}
                className="w-full"
              >
                {isEvaluating ? (
                  <>
                    <RefreshCw className="h-4 w-4 animate-spin mr-2" />
                    Evaluating…
                  </>
                ) : (
                  <>
                    <Microscope className="h-4 w-4 mr-2" />
                    Run suitability assessment
                  </>
                )}
              </Button>
              <p className="text-[10px] text-circuit-muted">
                Assessment is deterministic and evidence-based. Results are scoped
                to your organisation.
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
          {!selectedProfileId || !selectedApplicationId ? (
            <Card className="px-5 py-14 text-center">
              <Microscope className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
              <h2 className="mt-3 text-base font-semibold text-circuit-text">
                Select a material profile and application
              </h2>
              <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-circuit-muted">
                Choose a characterised material profile and an industrial
                application from the selector to run a suitability assessment.
              </p>
            </Card>
          ) : !profile || !application ? (
            <Card className="px-5 py-14 text-center">
              <Alert variant="error" title="Unable to load selection">
                Please check that the selected profile and application still exist.
              </Alert>
            </Card>
          ) : assessment ? (
            <>
              <header className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
                <div className="min-w-0">
                  <p className="eyebrow">Suitability assessment result</p>
                  <h2 className="mt-1 flex items-center gap-2 text-lg font-semibold tracking-tight text-circuit-text">
                    {profile.profile_name} → {application.preferred_name}
                  </h2>
                  <p className="mt-1 max-w-3xl text-xs leading-relaxed text-circuit-muted">
                    Organisation-scoped assessment. Evidence traceable to material
                    observations and source records.
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <OutcomeBadge outcome={assessment.overall_outcome ?? null} />
                  <Badge variant="neutral">
                    Score: {assessment.overall_score ?? '—'}{' '}
                    {assessment.overall_score !== null ? '%' : ''}
                  </Badge>
                  <Badge
                    variant={
                      assessment.assessment_status === 'COMPLETED'
                        ? 'emerald'
                        : 'cyan'
                    }
                  >
                    {assessment.assessment_status.replace(/_/g, ' ')}
                  </Badge>
                </div>
              </header>

              <dl className="grid gap-x-6 gap-y-2 px-4 py-3 text-xs sm:grid-cols-2 lg:grid-cols-4 sm:px-5">
                <div className="min-w-0">
                  <dt className="text-circuit-faint">Assessed</dt>
                  <dd className="font-mono text-circuit-text">
                    {formatDateTime(assessment.assessed_at)}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="text-circuit-faint">Material profile</dt>
                  <dd className="font-mono text-circuit-text break-all">
                    {profile.profile_name}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="text-circuit-faint">Application</dt>
                  <dd className="font-mono text-circuit-text break-all">
                    {application.preferred_name}
                  </dd>
                </div>
                <div className="min-w-0">
                  <dt className="text-circuit-faint">Sector</dt>
                  <dd className="font-mono text-circuit-text">
                    {application.industrial_sector ?? '—'}
                  </dd>
                </div>
              </dl>

              {/* Summary card */}
              <Card className="mt-4 overflow-hidden">
                <div className="border-b border-circuit-border px-4 py-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                    Overall assessment
                  </h3>
                </div>
                <div className="px-4 py-4">
                  <p className="text-sm leading-relaxed text-circuit-text">
                    {assessment.summary ?? 'No summary available.'}
                  </p>
                  {assessment.recommendation && (
                    <>
                      <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
                        <span className="font-semibold text-circuit-text">
                          Recommendation:
                        </span>{' '}
                        {assessment.recommendation}
                      </p>
                    </>
                  )}
                  {assessment.further_testing_required && (
                    <>
                      <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
                        <span className="font-semibold text-circuit-text">
                          Further testing required:
                        </span>{' '}
                        {assessment.further_testing_required}
                      </p>
                    </>
                  )}
                </div>
              </Card>

              {/* Requirement breakdown */}
              <section className="mt-4">
                <div className="flex items-center justify-between mb-3">
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-muted">
                    Requirement assessments
                  </h3>
                  <div className="flex gap-2 text-xs">
                    <span className="px-2 py-1 rounded bg-circuit-sage-light text-circuit-sage-dark border border-circuit-sage/30">
                      {satisfiedCount} satisfied
                    </span>
                    <span className="px-2 py-1 rounded bg-circuit-amber-light text-circuit-amber-dark border border-circuit-amber/30">
                      {partialCount} partial
                    </span>
                    <span className="px-2 py-1 rounded bg-circuit-error-light text-circuit-error border border-circuit-error/30">
                      {notSatisfiedCount} not satisfied
                    </span>
                    <span className="px-2 py-1 rounded bg-circuit-surface border border-circuit-border/30 text-circuit-muted">
                      {missingCount} missing
                    </span>
                    <span className="px-2 py-1 rounded bg-circuit-cyan/[0.1] text-cyan-100 border border-circuit-cyan/30">
                      {reviewCount} review
                    </span>
                  </div>
                </div>

                {requirementAssessments.length === 0 ? (
                  <Card className="px-5 py-10 text-center">
                    <ClipboardList className="mx-auto h-8 w-8 text-circuit-faint" aria-hidden="true" />
                    <p className="mt-3 text-sm text-circuit-muted">
                      No requirement assessments yet. Run the assessment to
                      evaluate each application requirement.
                    </p>
                  </Card>
                ) : (
                  <div className="space-y-3">
                    {requirementAssessments.map((ra) => {
                      return (
                        <Card
                          key={ra.id}
                          className="overflow-hidden border-circuit-border/60"
                        >
                          <div className="px-4 py-3">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="min-w-0">
                                <h4 className="font-semibold text-circuit-text">
                                  {ra.requirement_name ?? ra.requirement_code ?? 'Untitled requirement'}
                                </h4>
                                <p className="text-[11px] text-circuit-muted truncate max-w-[200px]">
                                  {ra.requirement_type ?? '—'}
                                  {ra.requirement_code ? ` · ${ra.requirement_code}` : ''}
                                </p>
                              </div>
                              <div className="flex items-center gap-2">
                                <OutcomeBadge outcome={ra.outcome} />
                                <GradeBadge grade={ra.comparability_grade ?? null} />
                              </div>
                            </div>
                            {ra.measured_value && (
                              <p className="mt-1 text-xs text-circuit-text">
                                Measured:{' '}
                                {ra.measured_value}
                                {ra.measured_unit ? ` {ra.measured_unit}` : ''}
                                {ra.conversion_factor !== null ? ` (×{formatNumber(ra.conversion_factor)})` : ''}
                              </p>
                            )}
                            {ra.conditions_match !== null && (
                              <p className="mt-1 text-xs text-circuit-muted">
                                Conditions match:{' '}
                                {ra.conditions_match ? 'Yes' : 'No'}
                              </p>
                            )}
                          </div>
                          {ra.rationale && (
                            <div className="border-t border-circuit-border/50 px-4 py-3">
                              <p className="text-[11px] leading-relaxed text-circuit-muted">
                                {ra.rationale}
                              </p>
                            </div>
                          )}
                          {ra.uncertainty_notes && (
                            <div className="border-t border-circuit-border/50 bg-circuit-amber-light px-4 py-3">
                              <p className="text-[11px] leading-relaxed text-circuit-amber-dark">
                                <TriangleAlert className="h-3 w-3 mr-1" />
                                Uncertainty: {ra.uncertainty_notes}
                              </p>
                            </div>
                          )}
                          {ra.further_testing_required && (
                            <div className="border-t border-circuit-border/50 bg-circuit-cyan-light px-4 py-3">
                              <p className="text-[11px] leading-relaxed text-circuit-cyan-dark">
                                <ClipboardList className="h-3 w-3 mr-1" />
                                Further testing: {ra.further_testing_required}
                              </p>
                            </div>
                          )}
                        </Card>
                      );
                    })}
                  </div>
                )}
              </section>

              {reportError && (
                <Alert variant="error" title="Report generation failed">
                  {reportError}
                </Alert>
              )}
              <div className="mt-4 flex items-center gap-2">
                <Button
                  variant="secondary"
                  onClick={() => {
                    setAssessment(null);
                    setRequirementAssessments([]);
                  }}
                >
                  <XCircle className="h-4 w-4 mr-2" />
                  New assessment
                </Button>
                <Button
                  onClick={handleEvaluate}
                  disabled={isEvaluating}
                >
                  <RefreshCw className="h-4 w-4" />
                  Re-evaluate
                </Button>
                <Button
                  onClick={handleGenerateReport}
                  disabled={
                    !selectedProfileId ||
                    !selectedApplicationId ||
                    isGeneratingReport
                  }
                  isLoading={isGeneratingReport}
                >
                  <FileText className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                  Generate report
                </Button>
              </div>
            </>
          ) : null}
        </main>
      </div>
    </PageContainer>
  );
}
