import { useState } from 'react';
import { Search, User, Building, FileText } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import type { CustodyEvent } from '@/types/fulfilment';

export function CustodyTimelinePage() {
  const [shipmentId, setShipmentId] = useState('');
  const [events, setEvents] = useState<CustodyEvent[]>([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    if (!shipmentId) return;
    setLoading(true);
    const data = await fulfilmentService.listCustodyEvents({ shipment_id: shipmentId });
    setEvents(data);
    setLoading(false);
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Chain of Custody"
        title="Custody Timeline"
        description="Append-only custody events. The timeline shows which organisation performed each action and when."
      />

      <Card className="p-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="relative">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-circuit-faint" />
            <Input
              placeholder="Shipment ID"
              value={shipmentId}
              onChange={(e) => setShipmentId(e.target.value)}
              className="pl-9"
            />
          </div>
          <Button onClick={load} disabled={!shipmentId || loading}>
            {loading ? 'Loading…' : 'Load Timeline'}
          </Button>
        </div>
      </Card>

      {loading && <div className="h-64 flex items-center justify-center">Loading events…</div>}

      {!loading && (
        <div className="overflow-x-auto border border-circuit-border rounded-xl">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                <th className="text-left pb-3">Occurred At</th>
                <th className="text-left pb-3">Event Type</th>
                <th className="text-left pb-3">Organisation</th>
                <th className="text-left pb-3">Actor User</th>
                <th className="text-left pb-3">Facility</th>
                <th className="text-left pb-3">Location</th>
                <th className="text-left pb-3">Document</th>
              </tr>
            </thead>
            <tbody>
              {events.map((e) => (
                <tr key={e.id} className="border-b">
                  <td className="pb-3 text-circuit-muted">
                    {new Date(e.occurred_at).toLocaleString()}
                  </td>
                  <td className="pb-3">
                    <Badge variant="neutral">{e.event_type}</Badge>
                  </td>
                  <td className="pb-3 font-medium text-circuit-text">
                    {e.actor_organisation_id.slice(0, 8)}
                    <User className="h-4 w-4 inline ml-1 text-circuit-faint" />
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {e.actor_user_id ? e.actor_user_id.slice(0, 8) : '—'}
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {e.facility_id ? e.facility_id.slice(0, 8) : '—'}
                    <Building className="h-4 w-4 inline ml-1 text-circuit-faint" />
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {e.location_reference || '—'}
                  </td>
                  <td className="pb-3 text-circuit-muted">
                    {e.document_reference || '—'}
                    <FileText className="h-4 w-4 inline ml-1 text-circuit-faint" />
                  </td>
                </tr>
              ))}
              {events.length === 0 && (
                <tr>
                  <td colSpan={7} className="pb-6 text-center text-circuit-faint">
                    No custody events found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </PageContainer>
  );
}
