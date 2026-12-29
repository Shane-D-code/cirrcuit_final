import { useParams } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ChevronRight, Clock } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';
import {
  applicationSuitabilityService,
} from './api.service';
import { formatDateTime } from '@/features/material-intelligence/utils';

export function RequirementVersionsPage() {
  const params = useParams<{
    applicationId: string;
    requirementId: string;
  }>();
  const applicationId = params.applicationId!;
  const requirementId = params.requirementId!;
  const versionsQuery = useQuery({
    queryKey: ['requirement-versions', applicationId, requirementId],
    queryFn: () =>
      applicationSuitabilityService.listRequirementVersions(
        applicationId,
        requirementId,
      ),
    enabled: true,
  });

  const requirementQuery = useQuery({
    queryKey: ['requirement', applicationId, requirementId],
    queryFn: async () => {
      const requirements =
        await applicationSuitabilityService.listRequirements(applicationId);
      return requirements.find((r) => r.id === requirementId);
    },
    enabled: true,
  });

  const versions = versionsQuery.data?.items ?? [];
  const requirement = requirementQuery.data;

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
                Requirement version history
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Clock className="h-6 w-6 text-circuit-cyan" aria-hidden="true" />
              Requirement Versions
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Version history for requirement{' '}
              <strong>{requirement?.preferred_name || requirementId}</strong>.
              Each version is an immutable snapshot captured when the requirement
              was created or updated, ensuring historical assessments remain
              reproducible.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="cyan">{versions.length} version{versions.length !== 1 ? 's' : ''}</Badge>
            <Badge variant="neutral">Immutable snapshots</Badge>
          </div>
        </div>
      </section>

      <div className="space-y-4">
        {versionsQuery.isLoading || requirementQuery.isLoading ? (
          <Card className="p-8 text-center">
            <Clock className="mx-auto h-6 w-6 text-circuit-faint animate-pulse" aria-hidden="true" />
            <p className="mt-2 text-sm text-circuit-muted">Loading version history…</p>
          </Card>
        ) : versions.length === 0 ? (
          <Card className="p-10 text-center">
            <Clock className="mx-auto h-6 w-6 text-circuit-faint" aria-hidden="true" />
            <p className="mt-2 text-sm font-medium text-circuit-text">
              No versions yet
            </p>
            <p className="mt-1 text-xs text-circuit-muted">
              Versions are created automatically when a requirement is created
              or updated.
            </p>
          </Card>
        ) : (
          <div className="space-y-2 p-3">
            {versions.map((version) => (
              <Card
                key={version.id}
                className="border-circuit-border/60 transition-colors hover:border-circuit-border-strong"
              >
                <div className="px-4 py-3">
                  <div className="flex items-center justify-between gap-2">
                    <div className="min-w-0">
                      <h4 className="font-semibold text-circuit-text truncate">
                        Version {version.version_number}
                      </h4>
                      <p className="text-[10px] text-circuit-muted">
                        {formatDateTime(version.created_at)}
                        {version.changed_by_user_id && (
                          <>
                            {' · '}
                            by {version.changed_by_user_id.slice(0, 8)}…
                          </>
                        )}
                        {version.change_reason && (
                          <>
                            {' · '}
                            {version.change_reason}
                          </>
                        )}
                      </p>
                    </div>
                    <Badge variant="neutral">Immutable</Badge>
                  </div>
                  <div className="mt-3 rounded-lg border border-circuit-border/60 bg-circuit-surface/40 p-3 overflow-x-auto">
                    <pre className="text-[10px] text-circuit-text overflow-x-auto whitespace-pre-wrap">
                      {JSON.stringify(version.snapshot_data, null, 2)}
                    </pre>
                  </div>
                </div>
              </Card>
            ))}
          </div>
        )}

        <div className="flex items-center gap-2">
          <Button
            size="sm"
            variant="outline"
            onClick={() => {
              window.history.back();
            }}
          >
            <ChevronRight className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
            Back
          </Button>
        </div>
      </div>
    </PageContainer>
  );
}
