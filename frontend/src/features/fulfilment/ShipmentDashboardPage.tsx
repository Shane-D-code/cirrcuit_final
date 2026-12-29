import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight, Truck, Clock, Package, AlertCircle } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { Select } from '@/components/ui/Select';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import { SHIPMENT_STATUSES } from '@/types/fulfilment';
import type { ShipmentPublic, ShipmentStatus } from '@/types/fulfilment';

const STATUS_LABELS: Record<ShipmentStatus, string> = {
  DRAFT: 'Draft',
  SCHEDULED: 'Scheduled',
  DISPATCHED: 'Dispatched',
  IN_TRANSIT: 'In Transit',
  DELIVERED: 'Delivered',
  PARTIALLY_DELIVERED: 'Partially Delivered',
  CANCELLED: 'Cancelled',
  EXCEPTION: 'Exception',
};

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

export function ShipmentDashboardPage() {
  const navigate = useNavigate();
  const [statusFilter, setStatusFilter] = useState<ShipmentStatus | undefined>();
  const [shipments, setShipments] = useState<ShipmentPublic[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    let active = true;
    setLoading(true);
    fulfilmentService
      .listShipments({
        status: statusFilter,
        page_size: 50,
      })
      .then((data) => {
        if (active) setShipments(data);
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [statusFilter]);

  if (loading) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">
          Loading shipments…
        </div>
      </PageContainer>
    );
  }

  const byStatus = SHIPMENT_STATUSES.map((s) => {
    const count = shipments.filter((x) => x.status === s).length;
    return { status: s, count };
  });

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Shipments"
        accent="amber"
        title="Shipment Dashboard"
        description="One order supports multiple shipments and loads. Track dispatch, transport and final buyer receipt."
      />

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {byStatus.map((item) => (
          <Card key={item.status} className="p-4">
            <div className="flex items-center justify-between">
              <div>
                <p className="text-[10px] uppercase tracking-[0.14em] text-circuit-muted">
                  {STATUS_LABELS[item.status]} Shipments
                </p>
                <h2 className="text-2xl font-bold text-circuit-text">
                  {item.count}
                </h2>
              </div>
              <div className="p-2 rounded-lg border border-circuit-amber/30 bg-circuit-amber-light">
                {item.status === 'DELIVERED' ? (
                  <Truck className="h-5 w-5 text-circuit-sage-dark" />
                ) : item.status === 'IN_TRANSIT' ? (
                  <Clock className="h-5 w-5 text-circuit-dusty-blue-dark" />
                ) : item.status === 'DISPATCHED' ? (
                  <Package className="h-5 w-5 text-circuit-amber-dark" />
                ) : (
                  <AlertCircle className="h-5 w-5 text-circuit-error" />
                )}
              </div>
            </div>
          </Card>
        ))}
      </div>

      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div className="flex items-center gap-2">
          <span className="text-sm text-circuit-faint">Filter by status</span>
          <Select
            value={statusFilter ?? ''}
            onValueChange={(v) => setStatusFilter((v || undefined) as ShipmentStatus | undefined)}
          >
            <option value="">All</option>
            {SHIPMENT_STATUSES.map((s) => (
              <option key={s} value={s}>
                {STATUS_LABELS[s]}
              </option>
            ))}
          </Select>
        </div>
        <Button onClick={() => navigate('/fulfilment/shipments/create')}>
          Create Shipment <ArrowRight className="h-4 w-4" />
        </Button>
      </div>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                <th className="text-left pb-3">Shipment</th>
                <th className="text-left pb-3">Order</th>
                <th className="text-left pb-3">Transporter</th>
                <th className="text-left pb-3">Status</th>
                <th className="text-right pb-3">Expected Qty</th>
                <th className="text-right pb-3">Planned Delivery</th>
              </tr>
            </thead>
            <tbody>
              {shipments.map((s) => (
                <tr
                  key={s.id}
                  onClick={() => navigate(`/fulfilment/shipments/${s.id}`)}
                  className="cursor-pointer group border-b hover:bg-circuit-muted/50 transition-colors"
                >
                  <td className="pb-3">
                    <div className="font-medium text-circuit-text">
                      #{s.id.slice(0, 8)}
                    </div>
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    #{s.order_id.slice(0, 8)}
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    #{s.transporter_id.slice(0, 8)}
                  </td>
                  <td className="pb-3">
                    <Badge variant={STATUS_TONE[s.status]}>
                      {STATUS_LABELS[s.status]}
                    </Badge>
                  </td>
                  <td className="pb-3 text-right text-circuit-muted">
                    {s.total_expected_quantity} {s.quantity_unit}
                  </td>
                  <td className="pb-3 text-right text-circuit-muted">
                    {s.planned_delivery_at
                      ? new Date(s.planned_delivery_at).toLocaleDateString()
                      : '—'}
                  </td>
                </tr>
              ))}
              {shipments.length === 0 && (
                <tr>
                  <td colSpan={6} className="pb-6 text-center text-circuit-faint">
                    No shipments found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>
    </PageContainer>
  );
}
