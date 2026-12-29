import { useEffect, useMemo, useState } from 'react';
import { useLocation, useNavigate, useParams } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Play, RefreshCw, ShieldCheck } from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Alert } from '@/components/ui/Alert';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { policyService } from './api.service';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import type { ComplianceAssessment } from '@/types/policy';
import { getApiError } from '@/utils/apiError';

export function ComplianceAssessmentPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { id: routeAssessmentId } = useParams<{ id: string }>();
  const queryClient = useQueryClient();

  const [showCreateForm, setShowCreateForm] = useState(
    location.pathname.endsWith('/assessments/new'),
  );
  const [assessmentIdInput, setAssessmentIdInput] = useState('');
  const [facilityId, setFacilityId] = useState('');
  const [intendedApplication, setIntendedApplication] = useState('');
  const [explanation, setExplanation] = useState('');
  const [formError, setFormError] = useState<string | null>(null);
  const [selectedAssessment, setSelectedAssessment] = useState<ComplianceAssessment | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (location.pathname.endsWith('/assessments/new')) {
      setShowCreateForm(true);
    }
  }, [location.pathname]);

  const assessmentsQuery = useQuery({
    queryKey: ['policy', 'assessments'],
    queryFn: () => policyService.listAssessments({ limit: 100 }),
    staleTime: 15_000,
  });

  const facilitiesQuery = useQuery({
    queryKey: ['network', 'facilities'],
    queryFn: () => knowledgeGraphService.listFacilities(),
    staleTime: 30_000,
  });

  // Memoize arrays to prevent unnecessary effect triggers
  const assessments = useMemo(() => assessmentsQuery.data ?? [], [assessmentsQuery.data]);
  const facilities = useMemo(() => facilitiesQuery.data ?? [], [facilitiesQuery.data]);

  useEffect(() => {
    if (routeAssessmentId && assessments.length > 0) {
      const found = assessments.find((a) => a.id === routeAssessmentId);
      if (found) setSelectedAssessment(found);
    }
  }, [routeAssessmentId, assessments]);

  const createMutation = useMutation({
    mutationFn: policyService.createAssessment,
    onSuccess: (created) => {
      setFormError(null);
      setAssessmentIdInput('');
      setIntendedApplication('');
      setExplanation('');
      setShowCreateForm(false);
      setSelectedAssessment(created);
      queryClient.invalidateQueries({ queryKey: ['policy', 'assessments'] });
      if (location.pathname.endsWith('/assessments/new')) {
        navigate('/compliance/assessments');
      }
    },
    onError: (err) => {
      setFormError(getApiError(err).message);
    },
  });

  const runMutation = useMutation({
    mutationFn: (assessmentUuid: string) =>
      policyService.runAssessment(assessmentUuid, {
        facility_id: selectedAssessment?.facility_id ?? undefined,
        intended_application: selectedAssessment?.intended_application ?? undefined,
      }),
    onSuccess: (updated) => {
      setActionError(null);
      setSelectedAssessment(updated);
      queryClient.invalidateQueries({ queryKey: ['policy', 'assessments'] });
    },
    onError: (err) => {
      setActionError(getApiError(err).message);
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!assessmentIdInput.trim()) {
      setFormError('Assessment identifier is required.');
      return;
    }
    createMutation.mutate({
      assessment_id: assessmentIdInput.trim(),
      facility_id: facilityId || null,
      intended_application: intendedApplication.trim() || null,
      decision_explanation: explanation.trim() || null,
      status: 'NOT_ASSESSED',
    });
  };

  const STATUS_CLASSES: Record<string, string> = {
    NOT_ASSESSED: 'bg-circuit-surface text-circuit-muted',
    EVIDENCE_REQUIRED: 'bg-circuit-amber-light text-circuit-amber-dark',
    UNDER_REVIEW: 'bg-circuit-dusty-blue-light text-circuit-dusty-blue-dark',
    REQUIREMENTS_SATISFIED: 'bg-circuit-sage-light text-circuit-sage-dark',
    REQUIREMENTS_NOT_SATISFIED: 'bg-circuit-error-light text-circuit-error',
    INDETERMINATE: 'bg-circuit-amber-light text-circuit-amber-dark',
    EXPIRED: 'bg-circuit-surface text-circuit-muted',
    SUPERSEDED: 'bg-circuit-surface text-circuit-muted',
  };

  if (assessmentsQuery.isPending) {
    return <LoadingState label="Loading assessments…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Compliance Assessment Workspace"
        description={
          "Immutable compliance assessments that evaluate applicable obligations against evidence. " +
          "Each assessment is a point-in-time snapshot and is never overwritten."
        }
        actions={
          <Button onClick={() => setShowCreateForm((v) => !v)}>
            <Plus className="h-4 w-4 mr-1" />
            New Assessment
          </Button>
        }
      />

      {showCreateForm && (
        <Card className="p-5">
          <form onSubmit={handleCreate} className="space-y-4">
            <h3 className="text-sm font-semibold text-circuit-text">New compliance assessment</h3>
            {formError && <Alert variant="error" title="Unable to create assessment">{formError}</Alert>}
            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                id="assessment-id"
                label="Assessment ID *"
                placeholder="e.g. ASSESS-SLAG-ROAD-001"
                value={assessmentIdInput}
                onChange={(e) => setAssessmentIdInput(e.target.value)}
              />
              <Select
                id="assessment-facility"
                label="Facility (optional)"
                value={facilityId}
                onChange={(e) => setFacilityId(e.target.value)}
              >
                <option value="">Organisation-wide</option>
                {facilities.map((f) => (
                  <option key={f.id} value={f.id}>{f.name}</option>
                ))}
              </Select>
              <Input
                id="assessment-application"
                label="Intended application"
                placeholder="e.g. Road construction aggregate"
                value={intendedApplication}
                onChange={(e) => setIntendedApplication(e.target.value)}
              />
              <Input
                id="assessment-explanation"
                label="Scope / notes"
                value={explanation}
                onChange={(e) => setExplanation(e.target.value)}
              />
            </div>
            <div className="flex items-center gap-2">
              <Button type="submit" isLoading={createMutation.isPending}>
                Create assessment
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setShowCreateForm(false);
                  if (location.pathname.endsWith('/assessments/new')) {
                    navigate('/compliance/assessments');
                  }
                }}
              >
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {assessments.length === 0 ? (
        <EmptyState
          title="No assessments yet"
          description="Create your first compliance assessment to evaluate regulatory obligations."
          action={
            <Button onClick={() => setShowCreateForm(true)}>New Assessment</Button>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/60">
                <th className="pb-3 font-medium text-circuit-secondary">Assessment ID</th>
                <th className="pb-3 font-medium text-circuit-secondary">Status</th>
                <th className="pb-3 font-medium text-circuit-secondary">Applicable</th>
                <th className="pb-3 font-medium text-circuit-secondary">Non-Applicable</th>
                <th className="pb-3 font-medium text-circuit-secondary">Assessed At</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-circuit-border/40">
              {assessments.map((a) => (
                <tr
                  key={a.id}
                  onClick={() => {
                    setActionError(null);
                    setSelectedAssessment(a);
                  }}
                  className="cursor-pointer hover:bg-circuit-surface/50 transition-colors"
                >
                  <td className="py-3 font-mono">{a.assessment_id}</td>
                  <td className="py-3">
                    <Badge className={STATUS_CLASSES[a.status] || ''}>
                      {a.status}
                    </Badge>
                  </td>
                  <td className="py-3">{a.applicable_obligation_ids.length}</td>
                  <td className="py-3">{a.non_applicable_obligation_ids.length}</td>
                  <td className="py-3">{a.assessed_at ?? '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {selectedAssessment && (
        <DetailDrawer
          open={true}
          onClose={() => setSelectedAssessment(null)}
          title={`Assessment — ${selectedAssessment.assessment_id}`}
          icon={ShieldCheck}
        >
          <div className="space-y-4">
            {actionError && <Alert variant="error" title="Evaluation failed">{actionError}</Alert>}
            <div className="grid gap-3 sm:grid-cols-2 text-xs">
              <div>
                <span className="block text-circuit-secondary uppercase text-[10px] font-mono">Status</span>
                <Badge className={STATUS_CLASSES[selectedAssessment.status] || ''}>
                  {selectedAssessment.status}
                </Badge>
              </div>
              <div>
                <span className="block text-circuit-secondary uppercase text-[10px] font-mono">Engine version</span>
                <span className="text-circuit-text font-mono">{selectedAssessment.assessment_engine_version}</span>
              </div>
              <div>
                <span className="block text-circuit-secondary uppercase text-[10px] font-mono">Applicable obligations</span>
                <span className="text-circuit-text">{selectedAssessment.applicable_obligation_ids.length}</span>
              </div>
              <div>
                <span className="block text-circuit-secondary uppercase text-[10px] font-mono">Missing evidence</span>
                <span className="text-circuit-text">{selectedAssessment.missing_evidence_ids.length}</span>
              </div>
            </div>
            {selectedAssessment.decision_explanation && (
              <div>
                <span className="block text-circuit-secondary uppercase text-[10px] font-mono mb-1">Decision explanation</span>
                <p className="rounded-lg border border-circuit-border bg-circuit-surface/50 p-3 text-xs text-circuit-text">
                  {selectedAssessment.decision_explanation}
                </p>
              </div>
            )}
            <div className="flex items-center gap-2 pt-2 border-t border-circuit-border/60">
              <Button
                size="sm"
                isLoading={runMutation.isPending}
                onClick={() => runMutation.mutate(selectedAssessment.id)}
              >
                <Play className="h-3.5 w-3.5 mr-1" />
                Run evaluation
              </Button>
              <Button
                size="sm"
                variant="outline"
                onClick={() => assessmentsQuery.refetch()}
              >
                <RefreshCw className="h-3.5 w-3.5 mr-1" />
                Refresh
              </Button>
            </div>
          </div>
        </DetailDrawer>
      )}
    </div>
  );
}
