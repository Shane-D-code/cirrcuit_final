import { useState } from 'react';
import { FileText, Shield } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge, type BadgeVariant } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import { DISPUTE_CATEGORIES } from '@/types/fulfilment';
import type { Dispute, DisputeCategory, DisputeStatus } from '@/types/fulfilment';

const CATEGORY_LABELS: Record<DisputeCategory, string> = {
  WEIGHT_DISCREPANCY: 'Weight Discrepancy',
  QUALITY_DISCREPANCY: 'Quality Discrepancy',
  DAMAGE: 'Damage',
  LATE_DELIVERY: 'Late Delivery',
  MISSING_DOCUMENT: 'Missing Document',
  OTHER: 'Other',
};

const STATUS_TONE: Record<DisputeStatus, BadgeVariant> = {
  OPEN: 'warning',
  IN_REVIEW: 'indigo',
  RESOLVED: 'success',
  REJECTED: 'error',
  CLOSED: 'muted',
};

export function DisputeCentrePage() {
  const [orgId, setOrgId] = useState('');
  const [disputes, setDisputes] = useState<Dispute[]>([]);
  const [loading, setLoading] = useState(false);
  const [openDispute, setOpenDispute] = useState(false);
  const [newDispute, setNewDispute] = useState({
    shipment_id: '',
    buyer_organisation_id: orgId,
    transporter_organisation_id: '',
    category: 'WEIGHT_DISCREPANCY' as DisputeCategory,
    title: '',
    description: '',
  });

  const load = async () => {
    setLoading(true);
    const data = await fulfilmentService.listDisputes({
      organisation_id: orgId || undefined,
    });
    setDisputes(data);
    setLoading(false);
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Dispute Centre"
        title="Disputes"
        description="Disputes are auditable. Authorised platform operators review and resolve disputes."
      />

      <Card className="p-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <Input
            placeholder="Organisation ID"
            value={orgId}
            onChange={(e) => setOrgId(e.target.value)}
          />
          <Button onClick={load} disabled={loading}>
            {loading ? 'Loading…' : 'Load Disputes'}
          </Button>
          {!openDispute && (
            <Button onClick={() => setOpenDispute(true)}>
              <FileText className="h-4 w-4 mr-2" /> Open Dispute
            </Button>
          )}
        </div>
      </Card>

      {loading && <div className="h-64 flex items-center justify-center">Loading…</div>}

      {!loading && (
        <div className="overflow-x-auto border border-circuit-border rounded-xl">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                <th className="text-left pb-3">Dispute</th>
                <th className="text-left pb-3">Category</th>
                <th className="text-left pb-3">Status</th>
                <th className="text-left pb-3">Buyer Org</th>
                <th className="text-left pb-3">Transporter Org</th>
              </tr>
            </thead>
            <tbody>
              {disputes.map((d) => (
                <tr key={d.id} className="border-b">
                  <td className="pb-3">
                    <div className="font-medium text-circuit-text">
                      #{d.id.slice(0, 8)}
                    </div>
                    <div className="text-xs text-circuit-faint">{d.title}</div>
                  </td>
                  <td className="pb-3 text-circuit-muted">{CATEGORY_LABELS[d.category]}</td>
                  <td className="pb-3">
                    <Badge variant={STATUS_TONE[d.status]}>{d.status}</Badge>
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {d.buyer_organisation_id.slice(0, 8)}
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {d.transporter_organisation_id.slice(0, 8)}
                  </td>
                </tr>
              ))}
              {disputes.length === 0 && (
                <tr>
                  <td colSpan={5} className="pb-6 text-center text-circuit-faint">
                    No disputes found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}

      {openDispute && (
        <Card className="p-6">
          <h3 className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint mb-4">
            Open a New Dispute
          </h3>
          <form className="space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                  Shipment ID
                </label>
                <Input
                  placeholder="shipment id"
                  value={newDispute.shipment_id}
                  onChange={(e) => setNewDispute({ ...newDispute, shipment_id: e.target.value })}
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                  Buyer Organisation ID
                </label>
                <Input
                  placeholder="buyer organisation id"
                  value={newDispute.buyer_organisation_id}
                  onChange={(e) =>
                    setNewDispute({ ...newDispute, buyer_organisation_id: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                  Transporter Organisation ID
                </label>
                <Input
                  placeholder="transporter organisation id"
                  value={newDispute.transporter_organisation_id}
                  onChange={(e) =>
                    setNewDispute({ ...newDispute, transporter_organisation_id: e.target.value })
                  }
                />
              </div>
              <div className="space-y-2">
                <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                  Category
                </label>
                <select
                  value={newDispute.category}
                  onChange={(e) =>
                    setNewDispute({ ...newDispute, category: e.target.value as DisputeCategory })
                  }
                  className="flex h-10 w-full rounded-md border border-circuit-border bg-circuit-background px-3 py-2 text-sm"
                >
                  {DISPUTE_CATEGORIES.map((c) => (
                    <option key={c} value={c}>
                      {CATEGORY_LABELS[c]}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Title
              </label>
              <Input
                placeholder="Dispute title"
                value={newDispute.title}
                onChange={(e) => setNewDispute({ ...newDispute, title: e.target.value })}
              />
            </div>
            <div className="space-y-2">
              <label className="text-[10px] uppercase tracking-[0.14em] text-circuit-faint block">
                Description
              </label>
              <Textarea
                placeholder="Describe the dispute"
                value={newDispute.description}
                onChange={(e) => setNewDispute({ ...newDispute, description: e.target.value })}
                rows={3}
              />
            </div>
            <div className="pt-2">
              <Shield className="h-4 w-4 mr-2 text-circuit-faint" />
              <span className="text-sm text-circuit-faint">
                Supporting evidence and responsible parties are recorded for audit. Platform
                operators review and resolve disputes.
              </span>
            </div>
            <div className="flex gap-2">
              <Button
                onClick={() => {
                  setOpenDispute(false);
                  setNewDispute({
                    shipment_id: '',
                    buyer_organisation_id: orgId,
                    transporter_organisation_id: '',
                    category: 'WEIGHT_DISCREPANCY',
                    title: '',
                    description: '',
                  });
                }}
              >
                Cancel
              </Button>
              <Button
                onClick={(e) => {
                  e.preventDefault();
                  fulfilmentService.createDispute(newDispute).then(() => {
                    setOpenDispute(false);
                    load();
                  });
                }}
              >
                Create Dispute
              </Button>
            </div>
          </form>
        </Card>
      )}
    </PageContainer>
  );
}
