import { useQuery } from '@tanstack/react-query';
import { Shield, RefreshCw } from 'lucide-react';
import { auditService } from '@/services/audit.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { formatDateTime, formatTimeAgo } from '@/utils/format';

export function AuditTrailPage() {
  const query = useQuery({
    queryKey: ['administration', 'audit'],
    queryFn: async () => auditService.listRecent(50),
    staleTime: 15_000,
  });

  const events = query.data ?? [];

  if (query.isPending) {
    return <LoadingState label="Loading audit trail…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <Shield className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
          <h2 className="text-lg font-serif font-medium text-circuit-text">
            Audit trail
          </h2>
        </div>
        <button
          onClick={() => query.refetch()}
          className="flex items-center gap-1 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 text-[10px] font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
        >
          <RefreshCw className="h-3 w-3" aria-hidden="true" />
          Refresh
        </button>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Append-only audit records for your organisation. Newest first. These
        records cannot be edited or deleted.
      </p>

      <Card className="p-0 overflow-hidden">
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'action',
                label: 'Action',
                render: (_value: unknown, row: { action: string }) => (
                  <span className="text-sm font-mono text-circuit-text">
                    {row.action.replace(/[._]/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())}
                  </span>
                ),
              },
              {
                key: 'actor',
                label: 'Actor',
                render: (_value: unknown, row: { actor_user_id: string | null }) => (
                  <span className="text-sm text-circuit-secondary">
                    {row.actor_user_id === null ? 'System' : 'Organisation member'}
                  </span>
                ),
              },
              {
                key: 'entity_type',
                label: 'Entity',
                render: (_value: unknown, row: { entity_type: string }) => (
                  <span className="text-sm font-mono text-circuit-secondary">
                    {row.entity_type}
                  </span>
                ),
              },
              {
                key: 'created_at',
                label: 'At',
                render: (_value: unknown, row: { created_at: string }) => (
                  <span
                    className="text-sm font-mono text-circuit-text"
                    title={formatDateTime(row.created_at)}
                  >
                    {formatTimeAgo(row.created_at)}
                  </span>
                ),
              },
            ]}
            data={events}
            getRowKey={(row) => row.id}
            emptyIcon={Shield}
            emptyTitle="No audit events"
            emptyDescription="Audit events appear here as your organisation uses CIRCUIT."
          />
        </div>
      </Card>

      {events.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Shield}
            title="No audit events yet"
            description="Sign-ins, profile changes and organisation updates will appear here."
          />
        </Card>
      )}
    </div>
  );
}
