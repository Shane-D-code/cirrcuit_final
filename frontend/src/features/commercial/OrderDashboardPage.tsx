import { Activity, ClipboardList, FileText } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import { DateText, OrderStatusBadge } from '@/features/commercial/components';
import { formatMoney } from '@/features/commercial/types';
import { useOrders } from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

const ORDER_STATUSES = [
  'DRAFT',
  'OFFERED',
  'ACCEPTED',
  'SCHEDULED',
  'IN_TRANSIT',
  'DELIVERED',
  'RECEIVED',
  'CLOSED',
  'CANCELLED',
  'DISPUTED',
];

export function OrderDashboardPage() {
  const [role, setRole] = useState('');
  const [status, setStatus] = useState('');
  const { data, isLoading, error, refetch } = useOrders({
    ...(role ? { role } : {}),
    ...(status ? { status } : {}),
  });
  const items = data?.items ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Order Dashboard
          </h2>
          <p className="text-sm text-circuit-secondary">
            Orders created by accepting a submitted offer revision, with frozen
            commercial terms.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <div className="w-40">
            <Select aria-label="Filter by role" value={role} onValueChange={setRole}>
              <option value="">All roles</option>
              <option value="buyer">Buyer</option>
              <option value="seller">Seller</option>
            </Select>
          </div>
          <div className="w-44">
            <Select
              aria-label="Filter by status"
              value={status}
              onValueChange={setStatus}
            >
              <option value="">All statuses</option>
              {ORDER_STATUSES.map((value) => (
                <option key={value} value={value}>
                  {value}
                </option>
              ))}
            </Select>
          </div>
        </div>
      </div>

      {isLoading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={ClipboardList}
          title="No orders yet"
          description="Accepting a submitted offer revision creates exactly one order with frozen terms."
        />
      ) : (
        <div className="space-y-3">
          {items.map((order) => {
            const breakdown = order.price_breakdown ?? {};
            return (
              <Card key={order.id} className="p-4">
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-mono text-xs text-circuit-secondary">
                        {order.id.slice(0, 8)}
                      </span>
                      <OrderStatusBadge status={order.status} />
                      <span className="eyebrow">Rev #{order.offer_revision_number}</span>
                    </div>
                    <p className="text-sm text-circuit-text">
                      {order.quantity} {order.quantity_unit} ·{' '}
                      <span className="font-mono">
                        {formatMoney(
                          breakdown.total_estimated_price as string | undefined,
                          String(breakdown.currency ?? 'INR'),
                        )}
                      </span>{' '}
                      · {order.delivery_terms}
                    </p>
                    <p className="text-xs text-circuit-secondary">
                      Created <DateText value={order.created_at} /> · Material profile{' '}
                      <span className="font-mono">{order.material_profile_version}</span>
                    </p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    <Link to={`/commercial/orders/${order.id}`}>
                      <Button variant="primary" size="sm">
                        <ClipboardList className="mr-1.5 h-4 w-4" />
                        Details
                      </Button>
                    </Link>
                    <Link to={`/commercial/orders/${order.id}/terms`}>
                      <Button variant="secondary" size="sm">
                        <FileText className="mr-1.5 h-4 w-4" />
                        Terms
                      </Button>
                    </Link>
                    <Link to={`/commercial/orders/${order.id}/activity`}>
                      <Button variant="ghost" size="sm">
                        <Activity className="mr-1.5 h-4 w-4" />
                        Activity
                      </Button>
                    </Link>
                  </div>
                </div>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
