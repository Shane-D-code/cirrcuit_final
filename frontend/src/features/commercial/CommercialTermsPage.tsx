import { ArrowLeft, Lock } from 'lucide-react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import {
  DateText,
  PriceBreakdown,
  ReferenceList,
} from '@/features/commercial/components';
import { useOrder } from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function CommercialTermsPage() {
  const { orderId = '' } = useParams();
  const { data: order, isLoading, error, refetch } = useOrder(orderId);

  if (isLoading) return <LoadingState />;
  if (error) {
    return (
      <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
    );
  }
  if (!order) {
    return <EmptyState title="Order not found" description="No order matches this ID." />;
  }

  const breakdown = order.price_breakdown ?? {};

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Commercial Terms
          </h2>
          <p className="text-sm text-circuit-secondary">
            Immutable snapshot frozen when offer revision #
            {order.offer_revision_number} was accepted.
          </p>
        </div>
        <Link to={`/commercial/orders/${order.id}`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Order Details
          </Button>
        </Link>
      </div>

      <Alert variant="info" title="Frozen at acceptance">
        <span className="inline-flex items-center gap-1.5">
          <Lock className="h-3.5 w-3.5" aria-hidden="true" />
          These terms, references and snapshots are read-only and cannot be modified
          after order creation.
        </span>
      </Alert>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-2">
        <Card className="p-5">
          <h3 className="eyebrow mb-3">Price breakdown</h3>
          <PriceBreakdown
            breakdown={breakdown}
            currency={String(breakdown.currency ?? 'INR')}
          />
        </Card>

        <Card className="p-5 space-y-2 text-sm">
          <h3 className="eyebrow mb-3">Delivery &amp; quantity</h3>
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
            <span className="text-circuit-secondary">Requested delivery date: </span>
            <span className="font-mono">{order.requested_delivery_date}</span>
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
          <p>
            <span className="text-circuit-secondary">Created: </span>
            <DateText value={order.created_at} />
          </p>
        </Card>

        <Card className="p-5 space-y-3">
          <h3 className="eyebrow">Material profile &amp; assessment snapshot</h3>
          <p className="text-sm">
            <span className="text-circuit-secondary">Material profile: </span>
            <span className="font-mono">{order.material_profile_id}</span>
          </p>
          <p className="text-sm">
            <span className="text-circuit-secondary">Profile version: </span>
            <span className="font-mono">{order.material_profile_version}</span>
          </p>
          <div>
            <p className="eyebrow mb-2">Assessment snapshot</p>
            <pre className="overflow-x-auto rounded-lg border border-circuit-border bg-circuit-surface p-3 font-mono text-[11px] text-circuit-text">
              {JSON.stringify(order.assessment_snapshot ?? {}, null, 2)}
            </pre>
          </div>
        </Card>

        <Card className="p-5 space-y-4">
          <ReferenceList
            title="Evidence references"
            references={order.evidence_references ?? []}
          />
          <ReferenceList
            title="Compliance references"
            references={order.compliance_references ?? []}
          />
        </Card>
      </div>
    </div>
  );
}
