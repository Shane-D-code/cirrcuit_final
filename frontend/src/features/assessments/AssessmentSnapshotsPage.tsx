import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Archive,
  Clock,
  FileText,
  History,
  Save,
  Shield,
} from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { useAuthStore } from '@/stores/authStore';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { formatDateTime } from '@/features/material-intelligence/utils';
import { applicationSuitabilityService } from '../application-suitability/api.service';
import { reportsService } from '@/features/reports/api.service';
import type { AssessmentSnapshot } from '@/types/report';

interface AssessmentSnapshotsPageProps {
  assessmentId?: string;
}

export function AssessmentSnapshotsPage({
  assessmentId,
}: AssessmentSnapshotsPageProps) {
  const queryClient = useQueryClient();
  const [snapshotName, setSnapshotName] = useState('');
  const [selectedSnapshot, setSelectedSnapshot] = useState<AssessmentSnapshot | null>(null);
  const [isCreating, setIsCreating] = useState(false);

  const assessmentsQuery = useQuery({
    queryKey: ['snapshots', 'assessments'],
    queryFn: async () => applicationSuitabilityService.listSuitabilityAssessments(),
    enabled: true,
  });

  const snapshotsQuery = useQuery({
    queryKey: ['snapshots', 'list', assessmentId],
    queryFn: async () => {
      const response = await reportsService.listSnapshots({
        suitability_assessment_id: assessmentId ?? undefined,
      });
      return response.items ?? [];
    },
    enabled: true,
  });

  const assessments = assessmentsQuery.data ?? [];
  const snapshots = snapshotsQuery.data ?? [];
  const targetAssessment =
    assessmentId ? assessments.find((a) => a.id === assessmentId) : null;

  const createSnapshot = useMutation({
    mutationFn: (payload: {
      suitability_assessment_id: string;
      snapshot_name: string;
    }) => reportsService.createSnapshot(payload),
    onSuccess: () => {
      setIsCreating(false);
      setSnapshotName('');
      void queryClient.invalidateQueries({
        queryKey: ['snapshots', 'list', assessmentId],
      });
    },
    onError: (err) => {
      setIsCreating(false);
      alert(getApiError(err).message);
    },
  });

  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  const latestSnapshot = snapshots.length > 0 ? snapshots[0] : null;

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-cyan shadow-[0_0_10px_rgba(6,182,212,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-cyan">
                Assessment snapshots
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Clock className="h-6 w-6 text-circuit-cyan" aria-hidden="true" />
              Point-in-time assessment snapshots
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Snapshots preserve the exact assessment inputs at a point in time —
              material profile version, observation versions, application
              requirements, standards edition, algorithm version, evaluation
              timestamp, reviewer, and results. Historical snapshots never change
              when current standards or observations change.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="neutral">Reproducible assessments</Badge>
            <Badge variant="cyan">Immutable snapshots</Badge>
          </div>
        </div>
      </section>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
        {/* Selector & create panel */}
        <aside className="min-w-0">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Create snapshot
              </h3>
            </div>
            <div className="px-4 py-4 space-y-4">
              {assessments.length === 0 ? (
                <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/25 px-4 py-10 text-center">
                  <Archive className="mx-auto h-6 w-6 text-circuit-faint" aria-hidden="true" />
                  <p className="mt-2 text-sm font-medium text-circuit-text">
                    No assessments available
                  </p>
                  <p className="mt-1 text-xs text-circuit-muted">
                    Run a suitability assessment first, then create a snapshot of
                    its results.
                  </p>
                </div>
              ) : (
                <>
                  <div className="space-y-2">
                    <label className="text-xs font-medium text-circuit-muted">
                      Assessment
                    </label>
                    <select
                      value={assessmentId ?? ''}
                      onChange={(e) => {
                        if (e.target.value) {
                          // Note: this is a read-only page launched from an assessment context;
                          // the assessmentId is typically passed via route param.
                        }
                      }}
                      className="w-full rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-circuit-emerald"
                      disabled
                    >
                      {assessments.map((a: { id: string; material_profile_id: string; application_id: string; overall_outcome: string | null }) => (
                        <option key={a.id} value={a.id}>
                          {a.material_profile_id} → {a.application_id} ({a.overall_outcome ?? '—'})
                        </option>
                      ))}
                    </select>
                    <p className="text-[10px] text-circuit-muted">
                      Current assessment:{' '}
                      {targetAssessment ? (
                        <span className="font-mono text-circuit-text">
                          {targetAssessment.material_profile_id} → {targetAssessment.application_id}
                        </span>
                      ) : (
                        <span className="text-circuit-faint">none selected</span>
                      )}
                    </p>
                  </div>

                  <div className="space-y-2">
                    <label className="text-xs font-medium text-circuit-muted">
                      Snapshot name
                    </label>
                    <Input
                      label="Snapshot name"
                      value={snapshotName}
                      onChange={(e) => setSnapshotName(e.target.value)}
                      placeholder="e.g. Pre-treatment Q3 2024"
                      disabled={!targetAssessment}
                    />
                  </div>

                  {targetAssessment ? (
                    <Button
                      onClick={() => {
                        if (!snapshotName.trim()) {
                          alert('Please enter a snapshot name.');
                          return;
                        }
                        setIsCreating(true);
                        createSnapshot.mutate({
                          suitability_assessment_id: targetAssessment.id,
                          snapshot_name: snapshotName.trim(),
                        });
                      }}
                      disabled={
                        isCreating ||
                        !snapshotName.trim() ||
                        !canWrite
                      }
                      className="w-full"
                      isLoading={isCreating}
                    >
                      <Save className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
                      {isCreating ? 'Creating snapshot…' : 'Create snapshot'}
                    </Button>
                  ) : null}

                  {!canWrite ? (
                    <p className="text-[11px] text-circuit-faint">
                      Read-only role: snapshot creation is unavailable.
                    </p>
                  ) : null}
                </>
              )}
            </div>
          </Card>
        </aside>

        {/* Snapshots list */}
        <main className="min-w-0">
          <div className="flex items-center justify-between gap-3 border-b border-circuit-border/60 px-4 py-3">
            <div>
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Snapshots
              </h3>
              <p className="mt-0.5 text-sm text-circuit-text">
                {snapshots.length} snapshot{snapshots.length !== 1 ? 's' : ''}
              </p>
            </div>
          </div>

          {snapshotsQuery.isPending ? (
            <div className="p-8 text-center">
              <div className="h-4 w-1/3 animate-pulse rounded bg-circuit-raised mx-auto" />
            </div>
          ) : snapshots.length === 0 ? (
            <Card className="p-10 text-center">
              <History className="mx-auto h-6 w-6 text-circuit-faint" aria-hidden="true" />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No snapshots yet
              </p>
              <p className="mt-1 text-xs text-circuit-muted">
                Create a snapshot to preserve an assessment's results at a point
                in time.
              </p>
            </Card>
          ) : (
            <div className="space-y-2 p-3">
              {snapshots.map((snapshot: AssessmentSnapshot) => (
                <Card
                  key={snapshot.id}
                  className={cn(
                    'overflow-hidden border-circuit-border/60 transition-colors hover:border-circuit-border-strong',
                    selectedSnapshot?.id === snapshot.id
                      ? 'border-circuit-cyan/50 bg-circuit-cyan/[0.03]'
                      : 'bg-circuit-void/25',
                  )}
                  onClick={() =>
                    setSelectedSnapshot(
                      selectedSnapshot?.id === snapshot.id ? null : snapshot
                    )
                  }
                >
                  <div className="px-4 py-3">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <h4 className="font-semibold text-circuit-text truncate">
                          {snapshot.snapshot_name}
                        </h4>
                        <div className="mt-1 flex flex-wrap items-center gap-2 text-[10px]">
                          <Badge variant="cyan">
                            v{snapshot.snapshot_version}
                          </Badge>
                          <Badge variant="neutral">
                            {formatDateTime(snapshot.created_at)}
                          </Badge>
                          {snapshot.created_by_user_id && (
                            <span className="font-mono text-circuit-faint">
                              by {snapshot.created_by_user_id.slice(0, 8)}…
                            </span>
                          )}
                        </div>
                      </div>
                      <Button
                        size="sm"
                        variant="ghost"
                        onClick={(e) => {
                          e.stopPropagation();
                          setSelectedSnapshot(
                            selectedSnapshot?.id === snapshot.id ? null : snapshot
                          );
                        }}
                      >
                        {selectedSnapshot?.id === snapshot.id ? 'Hide' : 'View'}
                      </Button>
                    </div>
                  </div>

                  {selectedSnapshot?.id === snapshot.id && (
                    <div className="border-t border-circuit-border/60 px-4 py-3 space-y-3">
                      <div className="space-y-2">
                        <div className="grid gap-x-4 gap-y-2 text-xs sm:grid-cols-2">
                          <div>
                            <dt className="text-circuit-faint">Assessment ID</dt>
                            <dd className="font-mono text-circuit-text truncate">
                              {snapshot.suitability_assessment_id}
                            </dd>
                          </div>
                          <div>
                            <dt className="text-circuit-faint">Organisation</dt>
                            <dd className="font-mono text-circuit-text">
                              {snapshot.organisation_id}
                            </dd>
                          </div>
                        </div>
                        <div className="rounded-lg border border-circuit-border/60 bg-circuit-surface/40 p-3 overflow-x-auto">
                          <pre className="text-[10px] text-circuit-text overflow-x-auto whitespace-pre-wrap">
                            {JSON.stringify(snapshot.snapshot_data, null, 2)}
                          </pre>
                        </div>
                      </div>
                      <div className="flex items-center gap-2 pt-2 border-t border-circuit-border/60">
                        <Button
                          size="sm"
                          variant="outline"
                          onClick={() => {
                            const dataStr = JSON.stringify(
                              snapshot.snapshot_data,
                              null,
                              2,
                            );
                            const blob = new Blob([dataStr], {
                              type: 'application/json',
                            });
                            const url = URL.createObjectURL(blob);
                            const a = document.createElement('a');
                            a.href = url;
                            a.download = `${snapshot.snapshot_name
                              .toLowerCase()
                              .replace(/\s+/g, '-')}-v${snapshot.snapshot_version}.json`;
                            a.click();
                            URL.revokeObjectURL(url);
                          }}
                        >
                          <FileText className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                          Export JSON
                        </Button>
                        <Button
                          size="sm"
                          variant="ghost"
                          onClick={() =>
                            setSelectedSnapshot(
                              selectedSnapshot?.id === snapshot.id ? null : snapshot
                            )
                          }
                        >
                          Close
                        </Button>
                      </div>
                    </div>
                  )}
                </Card>
              ))}
            </div>
          )}
        </main>
      </div>

      {latestSnapshot && (
        <Card className="p-4 border-circuit-cyan/30 bg-circuit-cyan/[0.02]">
          <div className="flex items-center gap-2">
            <Shield className="h-3.5 w-3.5 text-circuit-cyan" aria-hidden="true" />
            <p className="text-xs leading-relaxed text-circuit-text">
              Latest snapshot{' '}
              <span className="font-mono text-circuit-text">
                "{latestSnapshot.snapshot_name}" v{latestSnapshot.snapshot_version}
              </span>{' '}
              captures the assessment exactly as it was at{' '}
              <span className="font-mono text-circuit-text">
                {formatDateTime(latestSnapshot.created_at)}
              </span>
              . It will remain unchanged even if observations, standards, or
              requirements are subsequently updated.
            </p>
          </div>
        </Card>
      )}
    </PageContainer>
  );
}
