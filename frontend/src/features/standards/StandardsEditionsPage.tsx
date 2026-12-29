import { useQuery } from '@tanstack/react-query';
import { LayoutDashboard, FileText } from 'lucide-react';
import { standardsService } from './api.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Link } from 'react-router-dom';

export function StandardsEditionsPage() {
  const standardsQuery = useQuery({
    queryKey: ['standards', 'editions'],
    queryFn: async () => standardsService.listStandards(),
    staleTime: 15_000,
  });

  const standards = standardsQuery.data ?? [];

  if (standardsQuery.isPending) {
    return <LoadingState label="Loading editions…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <LayoutDashboard className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Edition history
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              Browse standards and their published editions. Open a standard to
              manage editions and clauses.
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
              { key: 'publisher', label: 'Publisher' },
              { key: 'status', label: 'Governance' },
            ]}
            data={standards}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={FileText}
            emptyTitle="No standards"
            emptyDescription="No standards are registered yet."
          />
        </div>
      </Card>

      {standards.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={FileText}
            title="No standards"
            description="Editions are managed within each standard. Create a standard to begin."
          />
        </Card>
      )}
    </div>
  );
}
