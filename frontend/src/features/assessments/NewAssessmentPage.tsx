import { useState, useCallback } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  Microscope,
  FileText,
  Play,
  ChevronRight,
  Folder,
} from 'lucide-react';
import {
  applicationSuitabilityService,
} from '@/features/application-suitability/api.service';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { reportsService } from '@/features/reports/api.service';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { WorkflowStepper } from '@/components/workflow/WorkflowStepper';
import { AssessmentResultCard } from '@/components/workspace/AssessmentResultCard';
import {
  type MaterialApplicationSuitability,
  type ApplicationRequirementAssessment,
} from '@/types/application-suitability';

const STEPS: Array<{
  label: string;
  description: string;
  status: 'pending' | 'active' | 'completed';
}> = [
  {
    label: 'Select material',
    description: 'Choose a characterised material profile.',
    status: 'pending',
  },
  {
    label: 'Select application',
    description: 'Choose the industrial application to assess against.',
    status: 'pending',
  },
  {
    label: 'Evaluate requirements',
    description: 'Run the evidence-based suitability evaluation.',
    status: 'pending',
  },
  {
    label: 'Review results',
    description: 'Review each requirement outcome and evidence.',
    status: 'pending',
  },
  {
    label: 'Generate report',
    description: 'Produce a decision-ready assessment report.',
    status: 'pending',
  },
];

export function NewAssessmentPage() {
  const [step, setStep] = useState(0);
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  const [selectedApplicationId, setSelectedApplicationId] = useState<
    string | null
  >(null);
  const [assessment, setAssessment] = useState<
    MaterialApplicationSuitability | null
  >(null);
  const [requirementAssessments, setRequirementAssessments] = useState<
    ApplicationRequirementAssessment[]
  >([]);
  const [isEvaluating, setIsEvaluating] = useState(false);
  const [isGenerating, setIsGenerating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const profilesQuery = useQuery({
    queryKey: ['assessments', 'profiles'],
    queryFn: async () => {
      const response = await materialIntelligenceService.listProfiles();
      return response.items ?? [];
    },
    staleTime: 15_000,
  });

  const applicationsQuery = useQuery({
    queryKey: ['assessments', 'applications'],
    queryFn: async () => applicationSuitabilityService.listApplications(),
    staleTime: 15_000,
  });

  const profiles = profilesQuery.data ?? [];
  const applications = applicationsQuery.data ?? [];

  const handleEvaluate = useCallback(async () => {
    if (!selectedProfileId || !selectedApplicationId) return;
    setIsEvaluating(true);
    setError(null);
    try {
      const response = await applicationSuitabilityService.evaluateSuitability({
        material_profile_id: selectedProfileId,
        application_id: selectedApplicationId,
      });
      setAssessment(response.assessment);
      setRequirementAssessments(response.requirement_assessments);
      setStep(3);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Suitability evaluation failed.',
      );
    } finally {
      setIsEvaluating(false);
    }
  }, [selectedProfileId, selectedApplicationId]);

  const handleGenerateReport = useCallback(async () => {
    if (!selectedProfileId || !selectedApplicationId) return;
    setIsGenerating(true);
    setError(null);
    try {
      await reportsService.generateReport({
        material_profile_id: selectedProfileId,
        application_id: selectedApplicationId,
      });
      setStep(4);
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : 'Report generation failed.',
      );
    } finally {
      setIsGenerating(false);
    }
  }, [selectedProfileId, selectedApplicationId]);

  const profile = profiles.find((p) => p.id === selectedProfileId) ?? null;
  const application = applications.find((a) => a.id === selectedApplicationId) ?? null;

  const stepStatus = STEPS.map((_, i) =>
    i < step ? 'completed' : i === step ? 'active' : 'pending',
  );

  const isLoading = profilesQuery.isPending || applicationsQuery.isPending;

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <Microscope className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
          <h2 className="text-lg font-serif font-medium text-circuit-text">
            New assessment
          </h2>
        </div>
        <LoadingState label="Loading materials and applications…" className="py-8" />
      </div>
    );
  }

  const outcomeTone: Record<string, string> = {
    SATISFIED: 'green',
    NOT_SATISFIED: 'error',
    PARTIALLY_SATISFIED: 'amber',
    EVIDENCE_MISSING: 'neutral',
    REQUIRES_TECHNICAL_REVIEW: 'indigo',
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Microscope className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          New assessment
        </h2>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Work through the assessment in order. Each requirement is evaluated
        individually against the material's observed evidence, with full
        traceability to the governing standard clause.
      </p>

      <WorkflowStepper
        steps={STEPS.map((s, i) => ({ ...s, status: stepStatus[i] }))}
      />

      {error && (
        <Card className="p-4">
          <p className="text-sm text-[#8a2a2a]">{error}</p>
        </Card>
      )}

      {/* Step 1: Select material */}
      {step === 0 && (
        <Card className="p-5">
          <h3 className="text-sm font-medium text-circuit-text mb-3">
            1. Select a characterised material
          </h3>
          {profiles.length === 0 ? (
            <EmptyState
              compact
              icon={Microscope}
              title="No material profiles"
              description="Create a material profile first (Resources → Materials) before running an assessment."
            />
          ) : (
            <div className="space-y-2">
              {profiles.map((p) => (
                <button
                  key={p.id}
                  onClick={() => {
                    setSelectedProfileId(p.id);
                    setStep(1);
                  }}
                  className={`w-full flex items-center justify-between gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors ${
                    selectedProfileId === p.id
                      ? 'border-circuit-primary bg-circuit-primary/5 text-circuit-primary'
                      : 'text-circuit-secondary hover:bg-circuit-surface hover:text-circuit-text'
                  }`}
                >
                  <div>
                    <p className="text-sm font-medium">{p.profile_name}</p>
                    <p className="text-[10px] font-mono text-circuit-secondary">
                      {p.profile_type} · {p.material_concept_id}
                    </p>
                  </div>
                  <span className="text-[10px] font-mono">
                    {p.observation_count ?? 0} observations
                  </span>
                </button>
              ))}
            </div>
          )}
        </Card>
      )}

      {/* Step 2: Select application */}
      {step === 1 && (
        <Card className="p-5">
          <div className="flex items-center justify-between mb-3">
            <h3 className="text-sm font-medium text-circuit-text">
              2. Select an industrial application
            </h3>
            <Button variant="ghost" size="sm" onClick={() => setStep(0)}>
              <ChevronRight className="h-3.5 w-3.5 rotate-180 mr-1" />
              Back
            </Button>
          </div>
          {applications.length === 0 ? (
            <EmptyState
              compact
              icon={FileText}
              title="No industrial applications"
              description="Register an industrial application before running an assessment."
            />
          ) : (
            <div className="space-y-2">
              {applications.map((a) => (
                <button
                  key={a.id}
                  onClick={() => {
                    setSelectedApplicationId(a.id);
                    setStep(2);
                  }}
                  className={`w-full flex items-center justify-between gap-3 rounded-lg border px-3 py-2.5 text-left transition-colors ${
                    selectedApplicationId === a.id
                      ? 'border-circuit-primary bg-circuit-primary/5 text-circuit-primary'
                      : 'text-circuit-secondary hover:bg-circuit-surface hover:text-circuit-text'
                  }`}
                >
                  <div>
                    <p className="text-sm font-medium">{a.preferred_name}</p>
                    <p className="text-[10px] font-mono text-circuit-secondary">
                      {a.application_code} · {a.industrial_sector ?? '—'}
                    </p>
                  </div>
                  <span className="text-[10px] font-mono">{a.scope}</span>
                </button>
              ))}
            </div>
          )}
        </Card>
      )}

      {/* Step 3: Evaluate */}
      {step === 2 && (
        <Card className="p-5">
          <h3 className="text-sm font-medium text-circuit-text mb-3">
            3. Evaluate requirements
          </h3>
          {profile && application && (
            <p className="text-sm text-circuit-secondary mb-4">
              {profile.profile_name} → {application.preferred_name}
            </p>
          )}
          <Button
            onClick={handleEvaluate}
            disabled={isEvaluating || !selectedProfileId || !selectedApplicationId}
            isLoading={isEvaluating}
            className="w-full"
          >
            {isEvaluating ? (
              <>
                <Play className="h-4 w-4 animate-spin mr-2" />
                Evaluating…
              </>
            ) : (
              <>
                <Microscope className="h-4 w-4 mr-2" />
                Run suitability evaluation
              </>
            )}
          </Button>
          <p className="mt-3 text-[10px] text-circuit-secondary">
            The engine compares each application requirement against the profile's
            material observations. Results are evidence-based; no scores are
            invented and no certification is issued.
          </p>
        </Card>
      )}

      {/* Step 4: Review results */}
      {step === 3 && assessment && profile && application && (
        <Card className="p-5 overflow-hidden">
          <div className="flex items-center justify-between mb-4">
            <div>
              <h3 className="text-sm font-medium text-circuit-text">
                4. Review results
              </h3>
              <p className="mt-0.5 text-sm text-circuit-secondary">
                {profile.profile_name} → {application.preferred_name}
              </p>
            </div>
            <div className="flex items-center gap-2">
              <Badge
                variant={
                  outcomeTone[
                    assessment.overall_outcome ?? 'EVIDENCE_MISSING'
                  ] as BadgeVariant
                }
                className="text-[10px]"
              >
                {assessment.overall_outcome
                  ?.replace(/_/g, ' ')
                  .replace(/\b\w/g, (ch) => ch.toUpperCase())}
              </Badge>
            </div>
          </div>

          {assessment.summary && (
            <div className="mb-4 p-3 rounded-lg border border-circuit-border bg-circuit-surface">
              <p className="text-sm text-circuit-secondary">{assessment.summary}</p>
            </div>
          )}

          <h4 className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary mb-3">
            Requirement assessments
          </h4>
          {requirementAssessments.length === 0 ? (
            <EmptyState
              compact
              icon={FileText}
              title="No requirement assessments"
              description="Run the evaluation to assess each requirement."
            />
          ) : (
            <div className="space-y-3">
              {requirementAssessments.map((ra) => (
                <AssessmentResultCard
                  key={ra.id}
                  requirement={
                    ra.requirement_name ?? ra.requirement_code ?? 'Untitled requirement'
                  }
                  outcome={ra.outcome}
                  observedValue={ra.measured_value}
                  unit={ra.measured_unit}
                  comparability={ra.comparability_grade ?? undefined}
                  standardClause={ra.standard_clause ?? undefined}
                  evidence={ra.evidence_record_id ?? undefined}
                  explanation={ra.rationale ?? undefined}
                  missingTests={ra.further_testing_required ?? undefined}
                  furtherTesting={ra.uncertainty_notes ?? undefined}
                />
              ))}
            </div>
          )}

          {assessment.recommendation && (
            <div className="mt-4 p-3 rounded-lg border border-[#23834E]/30 bg-[#23834E]/10">
              <p className="text-sm text-circuit-secondary">
                <span className="font-semibold text-circuit-text">Recommendation:</span>{' '}
                {assessment.recommendation}
              </p>
            </div>
          )}
        </Card>
      )}

      {/* Step 5: Generate report */}
      {step === 4 && (
        <Card className="p-5 text-center">
          <Folder className="mx-auto h-10 w-10 text-[#23834E]" aria-hidden="true" />
          <h3 className="mt-3 text-sm font-medium text-circuit-text">
            Assessment complete
          </h3>
          <p className="mt-1 text-sm text-circuit-secondary">
            Your suitability assessment has been reviewed and is ready for
            reporting.
          </p>
          <div className="mt-6 flex justify-center">
            <Button
              onClick={handleGenerateReport}
              disabled={isGenerating}
              isLoading={isGenerating}
              className="w-full md:w-48"
            >
              {isGenerating ? 'Generating report…' : 'Generate report'}
            </Button>
          </div>
        </Card>
      )}

      {step > 0 && step < 4 && (
        <div className="mt-6 flex justify-end">
          <Button variant="ghost" size="sm" onClick={() => setStep(step - 1)}>
            Back
          </Button>
        </div>
      )}
    </div>
  );
}
