import { Activity, ArrowLeft } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { ActivityTimeline } from '@/components/workspace/ActivityTimeline';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import {
  DateText,
  OrderStatusBadge,
} from '@/features/commercial/components';
import { useOrder, useOrderHistory } from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function OrderActivityTimelinePage() {
  const { orderId = '' } = useParams();
  const { data: order, error: orderError } = useOrder(orderId);
  const {
    data: history = [],
    isLoading,
    error,
    refetch,
  } = useOrderHistory(orderId);

  if (isLoading) return <LoadingState />;
  if (orderError || error) {
    return (
      <ErrorState
        message={getApiError(orderError ?? error).message}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Order Activity Timeline
          </h2>
          <p className="text-sm text-circuit-secondary">
            Every state transition is audited with the acting user and organisation.
          </p>
        </div>
        <Link to={`/commercial/orders/${orderId}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Order Details
          </Button>
        </Link>
      </div>

      {history.length === 0 ? (
        <EmptyState
          icon={Activity}
          title="No recorded transitions"
          description="Order lifecycle transitions will appear here as they occur."
        />
      ) : (
        <Card className="p-5">
          <ActivityTimeline
            events={[...history].reverse().map((entry) => ({
              id: entry.id,
              label: [
                entry.from_status ? `${entry.from_status} → ${entry.to_status}` : entry.to_status,
                entry.action,
              ].join(' · '),
              actor: `Org ${entry.actor_organisation_id.slice(0, 8)}${
                entry.actor_user_id ? ` · User ${entry.actor_user_id.slice(0, 8)}` : ''
              }`,
              time: entry.created_at,
              status: entry.to_status === 'DISPUTED' || entry.to_status === 'CANCELLED'
                ? 'error'
                : 'completed',
            }))}
          />

          <div className="mt-6 divide-y divide-circuit-border border-t border-circuit-border">
            {[...history].reverse().map((entry) => (
              <div key={entry.id} className="space-y-1 py-3 text-sm">
                <div className="flex flex-wrap items-center gap-2">
                  <OrderStatusBadge status={entry.to_status} />
                  <span className="font-mono text-xs text-circuit-text">
                    {entry.action}
                  </span>
                  <DateText value={entry.created_at} />
                </div>
                <p className="text-xs text-circuit-secondary">
                  Actor organisation:{' '}
                  <span className="font-mono">{entry.actor_organisation_id}</span>
                  {entry.actor_user_id ? (
                    <>
                      {' · '}User: <span className="font-mono">{entry.actor_user_id}</span>
                    </>
                  ) : null}
                </p>
                {Object.keys(entry.metadata ?? {}).length > 0 ? (
                  <pre className="overflow-x-auto rounded border border-circuit-border bg-circuit-surface p-2 font-mono text-[11px] text-circuit-secondary">
                    {JSON.stringify(entry.metadata, null, 2)}
                  </pre>
                ) : null}
              </div>
            ))}
          </div>
        </Card>
      )}

      {order ? (
        <p className="text-xs text-circuit-secondary">
          Order <span className="font-mono">{order.id}</span> · Current status{' '}
          <OrderStatusBadge status={order.status} />
        </p>
      ) : null}
    </div>
  );
}
