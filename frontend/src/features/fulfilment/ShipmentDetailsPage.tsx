import { useNavigate, useParams } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { Truck } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import type { Load, ShipmentPublic, ShipmentStatus } from '@/types/fulfilment';

const STATUS_TONE: Record<ShipmentStatus, BadgeVariant> = {
  DRAFT: 'muted',
  SCHEDULED: 'neutral',
  DISPATCHED: 'neutral',
  IN_TRANSIT: 'indigo',
  DELIVERED: 'success',
  PARTIALLY_DELIVERED: 'warning',
  CANCELLED: 'error',
  EXCEPTION: 'error',
};

export function ShipmentDetailsPage() {
  const { shipmentId } = useParams<{ shipmentId: string }>();
  const navigate = useNavigate();
  const [shipment, setShipment] = useState<ShipmentPublic | null>(null);
  const [loads, setLoads] = useState<Load[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    if (!shipmentId) return;
    let active = true;
    setLoading(true);
    Promise.all([
      fulfilmentService.getShipment(shipmentId),
      fulfilmentService.listLoads(shipmentId),
    ])
      .then(([s, l]) => {
        if (active) {
          setShipment(s);
          setLoads(l);
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [shipmentId]);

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
        eyebrow="Fulfilment · Shipment Details"
        title={`Shipment #${shipment?.id?.slice(0, 8)}`}
        description="Track dispatch, transport and final buyer receipt."
      />

      {!shipment ? null : (
        <>
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Shipment
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Status</span>
                  <Badge variant={STATUS_TONE[shipment.status]}>
                    {shipment.status}
                  </Badge>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Order</span>
                  <span className="text-circuit-muted">#{shipment.order_id.slice(0, 8)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Transporter</span>
                  <span className="text-circuit-muted">#{shipment.transporter_id.slice(0, 8)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Pickup Facility</span>
                  <span className="text-circuit-muted">#{shipment.pickup_facility_id.slice(0, 8)}</span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Delivery Facility</span>
                  <span className="text-circuit-muted">#{shipment.delivery_facility_id.slice(0, 8)}</span>
                </div>
              </div>
            </Card>

            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Timing
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Planned Dispatch</span>
                  <span className="text-circuit-muted">
                    {shipment.planned_dispatch_at || '—'}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Planned Delivery</span>
                  <span className="text-circuit-muted">
                    {shipment.planned_delivery_at || '—'}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Actual Dispatch</span>
                  <span className="text-circuit-muted">
                    {shipment.dispatched_at || '—'}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Actual Delivery</span>
                  <span className="text-circuit-muted">
                    {shipment.delivered_at || '—'}
                  </span>
                </div>
              </div>
            </Card>

            <Card className="p-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-3">
                Expected Quantity
              </h3>
              <div className="space-y-3">
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Total Expected</span>
                  <span className="text-circuit-text font-medium">
                    {shipment.total_expected_quantity} {shipment.quantity_unit}
                  </span>
                </div>
                <div className="flex justify-between text-sm">
                  <span className="text-circuit-faint">Transport Documents</span>
                  <span className="text-circuit-muted">See custody timeline</span>
                </div>
              </div>
            </Card>
          </div>

          <Card>
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                Loads
              </h3>
              <Button
                onClick={() => navigate('/fulfilment/weight-comparison')}
                size="sm"
              >
                <Truck className="h-4 w-4" /> View Weights
              </Button>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                    <th className="text-left pb-3">Load</th>
                    <th className="text-left pb-3">Vehicle</th>
                    <th className="text-left pb-3">Status</th>
                    <th className="text-right pb-3">Dispatch Weight</th>
                    <th className="text-right pb-3">Received Weight</th>
                  </tr>
                </thead>
                <tbody>
                  {loads.map((l) => (
                    <tr
                      key={l.id}
                      onClick={() => navigate(`/fulfilment/shipments/${shipmentId}/loads/${l.id}`)}
                      className="cursor-pointer border-b hover:bg-circuit-muted/50 transition-colors"
                    >
                      <td className="pb-3">
                        <div className="font-medium text-circuit-text">
                          {l.load_identifier}
                        </div>
                      </td>
                      <td className="pb-3 text-circuit-muted">#{l.vehicle_id.slice(0, 8)}</td>
                      <td className="pb-3">
                        <Badge variant="neutral">{l.status}</Badge>
                      </td>
                      <td className="pb-3 text-right text-circuit-muted">
                        {l.dispatch_weight ?? '—'}
                      </td>
                      <td className="pb-3 text-right text-circuit-muted">
                        {l.received_weight ?? '—'}
                      </td>
                    </tr>
                  ))}
                  {loads.length === 0 && (
                    <tr>
                      <td colSpan={5} className="pb-6 text-center text-circuit-faint">
                        No loads yet.
                      </td>
                    </tr>
                  )}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </PageContainer>
  );
}
