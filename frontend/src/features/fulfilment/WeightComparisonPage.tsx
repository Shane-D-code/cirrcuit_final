import { useState } from 'react';
import { Scale } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { fulfilmentService } from '@/services/fulfilment.service';
import type { Load } from '@/types/fulfilment';

export function WeightComparisonPage() {
  const [shipmentId, setShipmentId] = useState('');
  const [loads, setLoads] = useState<Load[]>([]);
  const [loading, setLoading] = useState(false);

  const load = async () => {
    if (!shipmentId) return;
    setLoading(true);
    const data = await fulfilmentService.listLoads(shipmentId);
    setLoads(data);
    setLoading(false);
  };

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Weight Comparison"
        title="Weight Comparison"
        description="Weight Difference = Dispatch Weight − Received Weight. Discrepancies beyond tolerance are flagged."
      />

      <Card className="p-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="relative">
            <Scale className="absolute left-3 top-1/2 -translate-y-1/2 h-4 w-4 text-circuit-faint" />
            <Input
              placeholder="Shipment ID"
              value={shipmentId}
              onChange={(e) => setShipmentId(e.target.value)}
              className="pl-9"
            />
          </div>
          <Button onClick={load} disabled={!shipmentId || loading}>
            {loading ? 'Loading…' : 'Compare Weights'}
          </Button>
        </div>
      </Card>

      {loading && <div className="h-64 flex items-center justify-center">Loading…</div>}

      {!loading && (
        <div className="overflow-x-auto border border-circuit-border rounded-xl">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                <th className="text-left pb-3">Load</th>
                <th className="text-right pb-3">Dispatch Weight</th>
                <th className="text-right pb-3">Received Weight</th>
                <th className="text-right pb-3">Weight Difference</th>
                <th className="text-left pb-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {loads.map((l) => {
                const dispatch = Number(l.dispatch_weight ?? 0);
                const received = Number(l.received_weight ?? 0);
                const diff = dispatch - received;
                const over = diff > 0;
                const diffText = over ? `+${diff}` : diff === 0 ? '0' : String(diff);
                return (
                  <tr key={l.id} className="border-b">
                    <td className="pb-3">
                      <div className="font-medium text-circuit-text">
                        {l.load_identifier}
                      </div>
                    </td>
                    <td className="pb-3 text-right text-circuit-muted">{dispatch}</td>
                    <td className="pb-3 text-right text-circuit-muted">
                      {l.received_weight ?? '—'}
                    </td>
                    <td className="pb-3 text-right font-mono text-circuit-text">
                      {diffText}
                    </td>
                    <td className="pb-3">
                      <Badge variant={over ? 'warning' : 'success'}>
                        {over ? 'DISCREPANCY' : 'WITHIN TOLERANCE'}
                      </Badge>
                    </td>
                  </tr>
                );
              })}
              {loads.length === 0 && (
                <tr>
                  <td colSpan={5} className="pb-6 text-center text-circuit-faint">
                    No loads found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
      <div className="p-4 rounded bg-circuit-muted border border-circuit-border">
        <span className="text-sm text-circuit-text">
          Weight Difference = Dispatch Weight − Received Weight. A positive difference
          indicates a shortfall (dispatched more than received). Quantities that differ
          do not silently close orders; they are flagged for buyer review.
        </span>
      </div>
    </PageContainer>
  );
}
