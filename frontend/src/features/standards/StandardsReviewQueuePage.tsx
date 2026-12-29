import { useQuery } from '@tanstack/react-query';
import { Shield } from 'lucide-react';
import { standardsService } from './api.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Link } from 'react-router-dom';

export function StandardsReviewQueuePage() {
  const standardsQuery = useQuery({
    queryKey: ['standards', 'review-queue'],
    queryFn: async () =>
      standardsService.listStandards({ verification_status: 'unverified' }),
    staleTime: 15_000,
  });

  const standards = standardsQuery.data ?? [];

  if (standardsQuery.isPending) {
    return <LoadingState label="Loading review queue…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Shield className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Clause review queue
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {standards.length} standard{standards.length !== 1 ? 's' : ''} with
              unverified clauses requiring governance review.
            </p>
            <p className="mt-1 text-[10px] text-circuit-secondary">
              Unverified clauses are never presented as authoritative published requirements.
            </p>
          </div>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'standard_id',
                label: 'Standard ID',
                render: (_v, row) => (
                  <Link
                    to={`/standards/${row.id}`}
                    className="text-sm font-mono font-medium text-circuit-text hover:text-circuit-primary"
                  >
                    {row.standard_id}
                  </Link>
                ),
              },
              { key: 'title', label: 'Title' },
              { key: 'status', label: 'Governance' },
            ]}
            data={standards}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={Shield}
            emptyTitle="Review queue is clear"
            emptyDescription="No standards await governance review."
          />
        </div>
      </Card>

      {standards.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Shield}
            title="Review queue is clear"
            description="No standards have unverified clauses awaiting governance review."
          />
        </Card>
      )}
    </div>
  );
}
