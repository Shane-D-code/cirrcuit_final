import { useQuery } from '@tanstack/react-query';
import { LayoutDashboard, Factory } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Link } from 'react-router-dom';

export function ProcessesPage() {
  const processesQuery = useQuery({
    queryKey: ['network', 'processes'],
    queryFn: async () => knowledgeGraphService.listProcesses(),
    staleTime: 15_000,
  });

  const processes = processesQuery.data ?? [];

  if (processesQuery.isPending) {
    return <LoadingState label="Loading processes…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <LayoutDashboard className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Industrial processes
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {processes.length} process{processes.length !== 1 ? 'es' : ''}
              registered across your facilities.
            </p>
          </div>
          <Factory className="h-5 w-5 text-circuit-secondary" aria-hidden="true" />
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'process_code',
                label: 'Process code',
                render: (_v, row) => (
                  <Link
                    to={`/network/processes/${row.id}`}
                    className="text-sm font-mono font-medium text-circuit-text hover:text-circuit-primary"
                  >
                    {row.process_code}
                  </Link>
                ),
              },
              { key: 'process_name', label: 'Process name' },
              { key: 'process_category', label: 'Category' },
              { key: 'industrial_sector', label: 'Sector' },
              { key: 'status', label: 'Status' },
            ]}
            data={processes}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={Factory}
            emptyTitle="No processes registered"
            emptyDescription="Register a process to map its inputs, outputs and associated materials."
          />
        </div>
      </Card>

      {processes.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Factory}
            title="No processes registered"
            description="Add a manufacturing, treatment or recovery process to map its material flows."
          />
        </Card>
      )}
    </div>
  );
}
