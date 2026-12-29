import { useQuery } from '@tanstack/react-query';
import { ArrowRight, Factory } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';

export function ResourceFlowsPage() {
  const flowsQuery = useQuery({
    queryKey: ['network', 'resource-flows'],
    queryFn: async () => knowledgeGraphService.listResourceFlows(),
    staleTime: 15_000,
  });

  const flows = flowsQuery.data ?? [];
  const actual = flows.filter(
    (f) => f.flow_type === 'ACTUAL_RESOURCE_TRANSFER',
  ).length;
  const potential = flows.filter(
    (f) => f.flow_type === 'POTENTIAL_RESOURCE_FLOW',
  ).length;

  if (flowsQuery.isPending) {
    return <LoadingState label="Loading resource flows…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2">
        <MetricCardFlow
          label="Actual resource transfers"
          value={actual}
          icon={ArrowRight}
          note="Verified as executed"
        />
        <MetricCardFlow
          label="Potential resource flows"
          value={potential}
          icon={ArrowRight}
          note="Identified, not yet transferred"
        />
      </div>

      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Factory className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Resource flows
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {flows.length} flow{flows.length !== 1 ? 's' : ''} recorded.
            </p>
            <p className="mt-1 text-[10px] text-circuit-secondary">
              Potential flows are distinguished from actual transfers and are
              never presented as confirmed transactions.
            </p>
          </div>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'flow_type',
                label: 'Flow type',
                render: (_v, row) => {
                  const isActual = row.flow_type === 'ACTUAL_RESOURCE_TRANSFER';
                  return (
                    <Badge
                      variant={isActual ? 'green' : 'indigo'}
                      className="text-[10px]"
                    >
                      {isActual ? 'Actual transfer' : 'Potential flow'}
                    </Badge>
                  );
                },
              },
              { key: 'quantity', label: 'Quantity' },
              { key: 'reporting_period', label: 'Reporting period' },
              { key: 'verification_status', label: 'Verification' },
            ]}
            data={flows}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={ArrowRight}
            emptyTitle="No resource flows"
            emptyDescription="Define resource flows between facilities and processes to track material movement."
          />
        </div>
      </Card>

      {flows.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={ArrowRight}
            title="No resource flows"
            description="Resource flows connect facilities and processes. Potential flows are proposals; actual transfers are verified movements."
          />
        </Card>
      )}
    </div>
  );
}

function MetricCardFlow({
  label,
  value,
  icon: Icon,
  note,
}: {
  label: string;
  value: number;
  icon: typeof ArrowRight;
  note: string;
}) {
  return (
    <Card className="p-5">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] font-medium uppercase tracking-[0.16em] text-circuit-secondary">
            {label}
          </p>
          <p className="mt-2 text-3xl font-serif text-circuit-text tracking-tight">
            {value}
          </p>
          <p className="mt-1 text-[10px] text-circuit-secondary uppercase tracking-[0.12em]">
            {note}
          </p>
        </div>
        <div className="flex shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-secondary">
          <Icon className="h-5 w-5" aria-hidden="true" />
        </div>
      </div>
    </Card>
  );
}
