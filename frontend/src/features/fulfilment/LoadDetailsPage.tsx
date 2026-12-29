import { useParams } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { FileText, FileCheck } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import type { Load, LoadStatus } from '@/types/fulfilment';

const STATUS_TONE: Record<LoadStatus, BadgeVariant> = {
  DRAFT: 'muted',
  DISPATCHED: 'neutral',
  IN_TRANSIT: 'indigo',
  DELIVERED: 'success',
  RECEIVED: 'success',
  REJECTED: 'error',
  EXCEPTION: 'warning',
};

export function LoadDetailsPage() {
  const { loadId } = useParams<{ loadId: string }>();
  const [load, setLoad] = useState<Load | null>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!loadId) return;
    let active = true;
    setLoading(true);
    fulfilmentService
      .getLoad(loadId)
      .then((l) => {
        if (active) setLoad(l);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [loadId]);

  if (loading) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">Loading…</div>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Load Details"
        title={`Load #${load?.load_identifier}`}
        description="Each load carries independent documentation: dispatch/delivery weights, weighbridge record and proof of delivery."
      />

      {!load ? null : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Load
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Status</span>
                  <Badge variant={STATUS_TONE[load.status]}>{load.status}</Badge>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Vehicle</span>
                  <span className="text-circuit-muted">#{load.vehicle_id.slice(0, 8)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Driver Reference</span>
                  <span className="text-circuit-muted">{load.driver_reference || '—'}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Quantity Unit</span>
                  <span className="text-circuit-muted">{load.quantity_unit}</span>
                </div>
              </div>
            </Card>

            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Timestamps
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Dispatched At</span>
                  <span className="text-circuit-muted">{load.dispatched_at || '—'}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Delivered At</span>
                  <span className="text-circuit-muted">{load.delivered_at || '—'}</span>
                </div>
              </div>
            </Card>

            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Weights
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Dispatch Weight</span>
                  <span className="text-circuit-text font-medium">{load.dispatch_weight ?? '—'}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Received Weight</span>
                  <span className="text-circuit-text font-medium">{load.received_weight ?? '—'}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Weight Difference</span>
                  <span className="text-circuit-text font-mono">
                    {load.weight_difference ?? '—'}
                  </span>
                </div>
              </div>
            </Card>
          </div>

          <Card>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                Documentation
              </h3>
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <Card className="p-4">
                <FileText className="h-5 w-5 text-circuit-faint mb-2" />
                <div className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-1">
                  Weighbridge Document
                </div>
                <div className="text-circuit-muted text-sm">
                  {load.weighbridge_document_id || 'Not attached'}
                </div>
              </Card>
              <Card className="p-4">
                <FileCheck className="h-5 w-5 text-circuit-success mb-2" />
                <div className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-1">
                  Proof of Delivery
                </div>
                <div className="text-circuit-muted text-sm">
                  {load.proof_of_delivery_id || 'Not attached'}
                </div>
              </Card>
            </div>
          </Card>
        </>
      )}
    </PageContainer>
  );
}
