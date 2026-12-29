import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { CheckCircle2, Mail } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Textarea } from '@/components/ui/Textarea';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import type { ReceiptStatus } from '@/types/fulfilment';

const RECEIPT_ACTIONS: Array<{ value: ReceiptStatus; label: string }> = [
  { value: 'CONFIRMED', label: 'Confirm Receipt' },
  { value: 'PARTIAL_ACCEPT', label: 'Partially Accept' },
  { value: 'REJECTED', label: 'Reject' },
];

export function DeliveryConfirmationPage() {
  const navigate = useNavigate();
  const [shipmentId, setShipmentId] = useState('');
  const [action, setAction] = useState<ReceiptStatus>('CONFIRMED');
  const [receivedQuantity, setReceivedQuantity] = useState('');
  const [dispatchWeight, setDispatchWeight] = useState('');
  const [rejectionReason, setRejectionReason] = useState('');
  const [submitting, setSubmitting] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitting(true);
    try {
      await fulfilmentService.recordBuyerReceipt({
        shipment_id: shipmentId,
        receipt_status: action,
        received_quantity: receivedQuantity,
        dispatch_weight: dispatchWeight,
        rejection_reason: rejectionReason || undefined,
        evidence_ids: [],
        order_kept_open: true,
      });
      navigate('/fulfilment/shipments');
    } catch {
      // errors handled by API envelope
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Buyer Receipt"
        title="Delivery Confirmation"
        description="Buyer confirms, partially accepts, or rejects receipt. Quantity discrepancies are flagged; orders are not silently closed."
      />

      <Card className="p-4">
        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Shipment ID
              </label>
              <Input
                placeholder="shipment id"
                value={shipmentId}
                onChange={(e) => setShipmentId(e.target.value)}
              />
            </div>
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Action
              </label>
              <div className="flex gap-2">
                {RECEIPT_ACTIONS.map((a) => (
                  <button
                    key={a.value}
                    type="button"
                    onClick={() => setAction(a.value)}
                    className={`flex-1 px-3 py-2 text-xs rounded border ${
                      action === a.value
                        ? 'bg-circuit-primary text-white border-circuit-primary'
                        : 'bg-circuit-card text-circuit-text border-circuit-border hover:bg-circuit-muted'
                    }`}
                  >
                    {a.label}
                  </button>
                ))}
              </div>
            </div>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Dispatch Weight
              </label>
              <Input type="number" value={dispatchWeight} onChange={(e) => setDispatchWeight(e.target.value)} />
            </div>
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Received Quantity
              </label>
              <Input type="number" value={receivedQuantity} onChange={(e) => setReceivedQuantity(e.target.value)} />
            </div>
          </div>
          {action === 'REJECTED' && (
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Rejection Reason
              </label>
              <Textarea value={rejectionReason} onChange={(e) => setRejectionReason(e.target.value)} rows={3} />
            </div>
          )}
          <div className="pt-2">
            <Mail className="h-4 w-4 mr-2 text-circuit-faint" />
            <span className="text-sm text-circuit-faint">
              Evidence may be attached; discrepancies are flagged and do not silently close orders.
            </span>
          </div>
          <Button type="submit" disabled={submitting || !shipmentId}>
            {submitting ? 'Recording…' : 'Record Receipt'}
          </Button>
        </form>
      </Card>

      <Card className="p-4 border border-circuit-border bg-circuit-muted/30">
        <CheckCircle2 className="h-4 w-4 text-circuit-success mr-2" />
        <span className="text-sm text-circuit-text">
          Weight Difference = Dispatch Weight − Received Weight. Results outside the
          configurable tolerance are flagged as disputes; the order remains open.
        </span>
      </Card>
    </PageContainer>
  );
}
