import { useParams, useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { ArrowLeft, LayoutDashboard, ClipboardList } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';

export function ProcessDetailPage() {
  const navigate = useNavigate();
  const { processId } = useParams<{ processId: string }>();

  const processQuery = useQuery({
    queryKey: ['network', 'process', processId],
    queryFn: async () => {
      if (!processId) throw new Error('Missing process ID');
      return knowledgeGraphService.getProcess(processId);
    },
    enabled: Boolean(processId),
  });

  const ioQuery = useQuery({
    queryKey: ['network', 'process-io', processId],
    queryFn: async () => {
      if (!processId) throw new Error('Missing process ID');
      return knowledgeGraphService.getProcessInputsOutputs(processId);
    },
    enabled: Boolean(processId),
  });

  const process = processQuery.data;

  if (!processId) return null;
  if (processQuery.isLoading) {
    return <LoadingState label="Loading process…" className="py-8" />;
  }
  if (processQuery.error) {
    return (
      <Card className="p-6 text-center">
        <p className="text-sm text-[#8a2a2a]">
          Process not found or not visible to your organisation.
        </p>
      </Card>
    );
  }
  if (!process) {
    return null;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <button
          onClick={() => navigate('/network/processes')}
          className="flex items-center gap-1.5 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
        >
          <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Back to processes
        </button>
      </div>

      <div className="grid gap-6 md:grid-cols-12 lg:grid-cols-[4fr_8fr]">
        <div className="md:col-span-4 lg:col-span-3 space-y-6">
          <Card className="p-5">
            <div className="flex items-center gap-3">
              <LayoutDashboard className="h-6 w-6 text-circuit-secondary shrink-0" aria-hidden="true" />
              <h2 className="font-serif text-lg font-medium text-circuit-text">
                {process.process_name}
              </h2>
            </div>
            <p className="mt-1 text-xs text-circuit-secondary break-all">
              {process.id}
            </p>
            <dl className="mt-5 space-y-3 text-sm">
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Code
                </dt>
                <dd className="text-circuit-text">{process.process_code}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Category
                </dt>
                <dd className="text-circuit-text">{process.process_category ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Sector
                </dt>
                <dd className="text-circuit-text">{process.industrial_sector ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Status
                </dt>
                <dd className="text-circuit-text">{process.status}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Version
                </dt>
                <dd className="text-circuit-text">{process.process_version}</dd>
              </div>
            </dl>
          </Card>
        </div>

        <div className="md:col-span-8 lg:col-span-9 space-y-6">
          <Card className="p-0 overflow-hidden">
            <div className="border-b border-circuit-border/70 px-5 py-4">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Inputs & outputs
              </h3>
            </div>
            <div className="grid gap-6">
              <div className="border rounded-xl border-circuit-border bg-circuit-card p-5">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-3">
                  Inputs
                </h4>
                {ioQuery.isPending ? (
                  <LoadingState label="Loading inputs…" />
                ) : ioQuery.isError ? (
                  <p className="text-sm text-[#8a2a2a]">
                    Unable to load inputs: {ioQuery.error?.message}
                  </p>
                ) : (ioQuery.data.inputs ?? []).length === 0 ? (
                  <EmptyState
                    compact
                    icon={ClipboardList}
                    title="No inputs"
                    description="This process has no recorded inputs."
                  />
                ) : (
                  <DataTable
                    columns={[
                      {
                        key: 'target_node_id',
                        label: 'Input node',
                        render: (_v, row) => (
                          <span className="text-sm font-medium text-circuit-text truncate max-w-[160px]">
                            {row.target_node_id}
                          </span>
                        ),
                      },
                      {
                        key: 'relationship_type',
                        label: 'Type',
                        render: (_v, row) => (
                          <span className="text-sm font-mono text-circuit-secondary">
                            {row.relationship_type}
                          </span>
                        ),
                      },
                      {
                        key: 'verification_status',
                        label: 'Verification',
                        render: (_v, row) => (
                          <Badge variant="neutral" className="text-[10px]">
                            {row.verification_status}
                          </Badge>
                        ),
                      },
                    ]}
                    data={ioQuery.data.inputs}
                    getRowKey={(row) => (row as { relationship_id: string }).relationship_id}
                  />
                )}
              </div>
              <div className="border rounded-xl border-circuit-border bg-circuit-card p-5">
                <h4 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-3">
                  Outputs
                </h4>
                {ioQuery.isPending ? (
                  <LoadingState label="Loading outputs…" />
                ) : ioQuery.isError ? (
                  <p className="text-sm text-[#8a2a2a]">
                    Unable to load outputs: {ioQuery.error?.message}
                  </p>
                ) : (ioQuery.data.outputs ?? []).length === 0 ? (
                  <EmptyState
                    compact
                    icon={ClipboardList}
                    title="No outputs"
                    description="This process has no recorded outputs."
                  />
                ) : (
                  <DataTable
                    columns={[
                      {
                        key: 'target_node_id',
                        label: 'Output node',
                        render: (_v, row) => (
                          <span className="text-sm font-medium text-circuit-text truncate max-w-[160px]">
                            {row.target_node_id}
                          </span>
                        ),
                      },
                      {
                        key: 'relationship_type',
                        label: 'Type',
                        render: (_v, row) => (
                          <span className="text-sm font-mono text-circuit-secondary">
                            {row.relationship_type}
                          </span>
                        ),
                      },
                      {
                        key: 'verification_status',
                        label: 'Verification',
                        render: (_v, row) => (
                          <Badge variant="neutral" className="text-[10px]">
                            {row.verification_status}
                          </Badge>
                        ),
                      },
                    ]}
                    data={ioQuery.data.outputs}
                    getRowKey={(row) => (row as { relationship_id: string }).relationship_id}
                  />
                )}
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
