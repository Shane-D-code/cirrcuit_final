import { useState } from 'react';
import { FileText, Upload } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';

const DOC_TYPES = [
  { label: 'Transport Document', key: 'transport' },
  { label: 'Weighbridge Document', key: 'weighbridge' },
  { label: 'Proof of Delivery', key: 'pod' },
];

export function DocumentInspectorPage() {
  const [shipmentId, setShipmentId] = useState('');
  const [filter, setFilter] = useState('');

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment · Documents"
        title="Document Inspector"
        description="Each load carries independent documentation: weighbridge records and proof of delivery."
      />

      <Card className="p-4">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <Input
            placeholder="Shipment ID"
            value={shipmentId}
            onChange={(e) => setShipmentId(e.target.value)}
          />
          <SelectFilter value={filter} onChange={setFilter} />
          <Button>
            <Upload className="h-4 w-4 mr-2" /> Attach Evidence
          </Button>
        </div>
      </Card>

      <Card>
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                <th className="text-left pb-3">Document</th>
                <th className="text-left pb-3">Type</th>
                <th className="text-left pb-3">Reference</th>
                <th className="text-left pb-3">Load</th>
                <th className="text-left pb-3">Status</th>
              </tr>
            </thead>
            <tbody>
              {[1, 2, 3].map((i) => (
                <tr key={i} className="border-b">
                  <td className="pb-3">
                    <FileText className="h-4 w-4 mr-2 text-circuit-faint" />
                    shipment_invoice_{i}.pdf
                  </td>
                  <td className="pb-3">
                    <Badge variant="neutral">{DOC_TYPES[i - 1].label}</Badge>
                  </td>
                  <td className="pb-3 text-circuit-muted">DOC-{i}</td>
                  <td className="pb-3 text-circuit-muted">LOAD-{i}</td>
                  <td className="pb-3">
                    <Badge variant="success">Attached</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </PageContainer>
  );
}

function SelectFilter({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  return (
    <select
      value={value}
      onChange={(e) => onChange(e.target.value)}
      className="flex h-10 w-full rounded-md border border-circuit-border bg-circuit-background px-3 py-2 text-sm ring-offset-white file:border-0 file:bg-transparent file:text-sm file:font-medium placeholder:text-circuit-muted focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-ring focus-visible:ring-offset-2 disabled:cursor-not-allowed disabled:opacity-50"
    >
      <option value="">All Documents</option>
      {DOC_TYPES.map((d) => (
        <option key={d.key} value={d.key}>
          {d.label}
        </option>
      ))}
    </select>
  );
}
