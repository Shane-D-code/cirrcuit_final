import { useQuery } from '@tanstack/react-query';
import { ClipboardList, FileText } from 'lucide-react';
import { applicationSuitabilityService } from '@/features/application-suitability/api.service';
import { Card } from '@/components/ui/Card';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { formatDateTime } from '@/utils/format';

export function AssessmentHistoryPage() {
  const assessmentsQuery = useQuery({
    queryKey: ['assessments', 'history'],
    queryFn: async () => applicationSuitabilityService.listSuitabilityAssessments(),
    staleTime: 15_000,
  });

  const assessments = assessmentsQuery.data ?? [];

  if (assessmentsQuery.isPending) {
    return <LoadingState label="Loading assessment history…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <ClipboardList className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Assessment history
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {assessments.length} completed assessment{assessments.length !== 1 ? 's' : ''}
            </p>
          </div>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'assessed_at',
                label: 'Assessed at',
                render: (_v, row) => (
                  <span className="text-sm font-mono text-circuit-text">
                    {formatDateTime(row.assessed_at)}
                  </span>
                ),
              },
              {
                key: 'overall_outcome',
                label: 'Outcome',
                render: (_v, row) => {
                  const tone: Record<string, string> = {
                    SATISFIED: 'green',
                    NOT_SATISFIED: 'error',
                    PARTIALLY_SATISFIED: 'amber',
                    EVIDENCE_MISSING: 'neutral',
                    REQUIRES_TECHNICAL_REVIEW: 'indigo',
                  };
                  const outcome = row.overall_outcome ?? 'EVIDENCE_MISSING';
                  return (
                    <Badge
                      variant={(tone[outcome] ?? 'neutral') as BadgeVariant}
                      className="text-[10px]"
                    >
                      {outcome.replace(/_/g, ' ').replace(/\b\w/g, (ch: string) => ch.toUpperCase())}
                    </Badge>
                  );
                },
              },
              {
                key: 'assessment_status',
                label: 'Status',
                render: (_v, row) => (
                  <Badge variant="neutral" className="text-[10px]">
                    {row.assessment_status}
                  </Badge>
                ),
              },
            ]}
            data={assessments}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={FileText}
            emptyTitle="No assessments yet"
            emptyDescription="Run a suitability assessment to see it appear here."
          />
        </div>
      </Card>

      {assessments.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={ClipboardList}
            title="No assessment history"
            description="Completed suitability assessments appear here once they have been run."
          />
        </Card>
      )}
    </div>
  );
}
