import { Bell, RefreshCw } from 'lucide-react';
import { useState } from 'react';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import {
  CommercialError,
  DateText,
} from '@/features/commercial/components';
import { NOTIFICATION_STATUS_TONES } from '@/features/commercial/types';
import {
  useDeliverNotifications,
  useNotifications,
} from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function NotificationsPage() {
  const [status, setStatus] = useState('');
  const { data, isLoading, error, refetch } = useNotifications(
    status ? { status } : undefined,
  );
  const deliver = useDeliverNotifications();
  const [actionError, setActionError] = useState<unknown>(null);
  const [deliveryMessage, setDeliveryMessage] = useState<string | null>(null);
  const items = data?.items ?? [];

  const handleDeliver = async () => {
    setActionError(null);
    setDeliveryMessage(null);
    try {
      const result = await deliver.mutateAsync(100);
      setDeliveryMessage(`Delivered ${result.delivered} pending notification(s).`);
    } catch (err) {
      setActionError(err);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Notifications
          </h2>
          <p className="text-sm text-circuit-secondary">
            Durable in-app notification events with retry-safe delivery attempts.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="w-44">
            <Select
              aria-label="Filter notification status"
              value={status}
              onValueChange={setStatus}
            >
              <option value="">All statuses</option>
              <option value="PENDING">Pending</option>
              <option value="SENT">Sent</option>
              <option value="FAILED">Failed</option>
            </Select>
          </div>
          <Button
            variant="secondary"
            size="sm"
            isLoading={deliver.isPending}
            onClick={() => void handleDeliver()}
          >
            <RefreshCw className="mr-1.5 h-4 w-4" />
            Deliver Pending
          </Button>
        </div>
      </div>

      <CommercialError error={actionError} />
      {deliveryMessage ? (
        <p className="text-sm text-circuit-primary">{deliveryMessage}</p>
      ) : null}

      {isLoading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Bell}
          title="No notification events"
          description="Quote requests, offers, acceptances, expiries and order events are recorded here for your organisation."
        />
      ) : (
        <div className="space-y-3">
          {items.map((event) => (
            <Card key={event.id} className="p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="eyebrow">{event.type.replace(/_/g, ' ')}</span>
                  <Badge
                    variant={NOTIFICATION_STATUS_TONES[event.status]}
                  >
                    {event.status}
                  </Badge>
                  <span className="font-mono text-xs text-circuit-secondary">
                    {event.entity_type}
                    {event.entity_id ? ` ${event.entity_id.slice(0, 8)}` : ''}
                  </span>
                </div>
                <DateText value={event.created_at} />
              </div>
              {event.status === 'FAILED' && event.last_error ? (
                <p className="mt-2 text-xs text-circuit-danger">{event.last_error}</p>
              ) : null}
              <p className="mt-1 text-xs text-circuit-secondary">
                Attempts: {event.attempts}/{event.max_attempts}
                {event.sent_at ? ' · Sent ' : ''}
                {event.sent_at ? <DateText value={event.sent_at} /> : null}
              </p>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
