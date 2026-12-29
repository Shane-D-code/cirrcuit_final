import { Activity, FileText } from 'lucide-react';
import { useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import {
  CommercialError,
  DateText,
  OrderStatusBadge,
  PriceBreakdown,
} from '@/features/commercial/components';
import { availableOrderTransitions } from '@/features/commercial/types';
import type { CommercialParty, OrderStatus } from '@/features/commercial/types';
import { useOrder, useTransitionOrder } from '@/features/commercial/useCommercial';
import { useAuthStore } from '@/stores/authStore';
import { getApiError } from '@/utils/apiError';

export function OrderDetailsPage() {
  const { orderId = '' } = useParams();
  const user = useAuthStore((state) => state.user);
  const { data: order, isLoading, error, refetch } = useOrder(orderId);
  const transitionOrder = useTransitionOrder();
  const [comment, setComment] = useState('');
  const [actionError, setActionError] = useState<unknown>(null);

  if (isLoading) return <LoadingState />;
  if (error) {
    return (
      <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
    );
  }
  if (!order) {
    return <EmptyState title="Order not found" description="No order matches this ID." />;
  }

  let party: CommercialParty | null = null;
  if (user?.organisation_id === order.buyer_organisation_id) party = 'buyer';
  else if (user?.organisation_id === order.seller_organisation_id) party = 'seller';

  const transitions = party
    ? availableOrderTransitions(order.status, party)
    : [];

  const handleTransition = async (toStatus: OrderStatus) => {
    setActionError(null);
    try {
      await transitionOrder.mutateAsync({
        orderId: order.id,
        toStatus,
        comment: comment.trim() || undefined,
      });
      setComment('');
    } catch (err) {
      setActionError(err);
    }
  };

  const breakdown = order.price_breakdown ?? {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Order <span className="font-mono">{order.id.slice(0, 8)}</span>
          </h2>
          <p className="text-sm text-circuit-secondary">
            Created from accepted offer revision #{order.offer_revision_number}.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <OrderStatusBadge status={order.status} />
          <Link to={`/commercial/orders/${order.id}/terms`}>
            <Button variant="secondary" size="sm">
              <FileText className="mr-1.5 h-4 w-4" />
              Commercial Terms
            </Button>
          </Link>
          <Link to={`/commercial/orders/${order.id}/activity`}>
            <Button variant="ghost" size="sm">
              <Activity className="mr-1.5 h-4 w-4" />
              Activity Timeline
            </Button>
          </Link>
        </div>
      </div>

      <CommercialError error={actionError} />

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="eyebrow mb-3">Frozen commercial snapshot</h3>
          <PriceBreakdown
            breakdown={breakdown}
            currency={String(breakdown.currency ?? 'INR')}
          />
          <div className="mt-3 space-y-1 border-t border-circuit-border pt-3 text-sm">
            <p>
              <span className="text-circuit-secondary">Quantity: </span>
              <span className="font-mono">
                {order.quantity} {order.quantity_unit}
              </span>
            </p>
            <p>
              <span className="text-circuit-secondary">Delivery terms: </span>
              <span className="font-mono">{order.delivery_terms}</span>
            </p>
            <p>
              <span className="text-circuit-secondary">Requested delivery: </span>
              <span className="font-mono">{order.requested_delivery_date}</span>
            </p>
            <p>
              <span className="text-circuit-secondary">Material profile version: </span>
              <span className="font-mono">{order.material_profile_version}</span>
            </p>
          </div>
        </Card>

        <Card className="p-5 space-y-3 text-sm">
          <h3 className="eyebrow">Parties &amp; references</h3>
          <p>
            <span className="text-circuit-secondary">Buyer organisation: </span>
            <span className="font-mono">{order.buyer_organisation_id}</span>
          </p>
          <p>
            <span className="text-circuit-secondary">Seller organisation: </span>
            <span className="font-mono">{order.seller_organisation_id}</span>
          </p>
          <p>
            <span className="text-circuit-secondary">Supply listing: </span>
            <span className="font-mono">{order.supply_listing_id}</span>
          </p>
          <p>
            <span className="text-circuit-secondary">Demand listing: </span>
            <span className="font-mono">{order.demand_listing_id}</span>
          </p>
          <p>
            <span className="text-circuit-secondary">Accepted offer: </span>
            <span className="font-mono">{order.offer_id}</span>
          </p>
          {order.quote_request_id ? (
            <p>
              <Link
                to={`/commercial/quotes/${order.quote_request_id}/negotiation`}
                className="text-circuit-primary underline"
              >
                View negotiation history
              </Link>
            </p>
          ) : null}
          <p className="text-xs text-circuit-secondary">
            Created <DateText value={order.created_at} /> · Updated{' '}
            <DateText value={order.updated_at} /> · Version {order.version}
          </p>
        </Card>
      </div>

      <Card className="p-5">
        <h3 className="eyebrow mb-2">Order lifecycle</h3>
        <p className="mb-3 text-sm text-circuit-secondary">
          Authorised transitions for your organisation:{' '}
          {party ? party.toUpperCase() : 'not a party to this order'}. Every transition
          is appended to the immutable activity timeline; frozen terms cannot be edited.
        </p>
        {transitions.length === 0 ? (
          <p className="text-sm text-circuit-secondary">
            No transitions available from {order.status}.
          </p>
        ) : (
          <div className="space-y-3">
            <div className="max-w-md">
              <Input
                label="Transition comment (optional)"
                value={comment}
                onChange={(e) => setComment(e.target.value)}
                placeholder="Context recorded in the audit trail"
              />
            </div>
            <div className="flex flex-wrap gap-2">
              {transitions.map((toStatus) => (
                <Button
                  key={toStatus}
                  variant={toStatus === 'CANCELLED' || toStatus === 'DISPUTED' ? 'danger' : 'primary'}
                  size="sm"
                  disabled={transitionOrder.isPending}
                  onClick={() => void handleTransition(toStatus)}
                >
                  {toStatus.replace('_', ' ')}
                </Button>
              ))}
            </div>
          </div>
        )}
      </Card>
    </div>
  );
}
