import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import type {
  OfferStatus,
  OrderStatus,
  QuoteRequestStatus,
} from '@/features/commercial/types';
import {
  OFFER_STATUS_TONES,
  ORDER_STATUS_TONES,
  QUOTE_REQUEST_STATUS_TONES,
  formatMoney,
} from '@/features/commercial/types';
import { getApiError } from '@/utils/apiError';
import { formatDateTime } from '@/utils/format';

export function QuoteStatusBadge({ status }: { status: QuoteRequestStatus }) {
  return <Badge variant={QUOTE_REQUEST_STATUS_TONES[status]}>{status}</Badge>;
}

export function OfferStatusBadge({ status }: { status: OfferStatus }) {
  return <Badge variant={OFFER_STATUS_TONES[status]}>{status}</Badge>;
}

export function OrderStatusBadge({ status }: { status: OrderStatus }) {
  return <Badge variant={ORDER_STATUS_TONES[status]}>{status}</Badge>;
}

export function CommercialError({ error }: { error: unknown }) {
  if (!error) return null;
  return (
    <Alert variant="error" title="Request failed">
      {getApiError(error).message}
    </Alert>
  );
}

export function PriceBreakdown({
  breakdown,
  currency = 'INR',
}: {
  breakdown: Record<string, unknown>;
  currency?: string;
}) {
  const resolvedCurrency = String(breakdown.currency ?? currency);
  const rows: Array<{ label: string; value: unknown; emphasis?: boolean }> = [
    { label: 'Material price', value: breakdown.material_price },
    { label: 'Freight', value: breakdown.freight },
    { label: 'Handling', value: breakdown.handling },
    { label: 'Taxes', value: breakdown.taxes },
    { label: 'Supplier contribution', value: breakdown.supplier_contribution },
    {
      label: 'Total estimated price',
      value: breakdown.total_estimated_price,
      emphasis: true,
    },
  ];

  return (
    <dl className="divide-y divide-circuit-border text-sm">
      {rows.map((row) => (
        <div key={row.label} className="flex items-center justify-between gap-4 py-2.5">
          <dt className="text-circuit-secondary">{row.label}</dt>
          <dd
            className={
              row.emphasis
                ? 'font-mono font-semibold text-circuit-text'
                : 'font-mono text-circuit-text'
            }
          >
            {formatMoney(row.value as string | number | null | undefined, resolvedCurrency)}
          </dd>
        </div>
      ))}
    </dl>
  );
}

export function ReferenceList({
  title,
  references,
}: {
  title: string;
  references: Array<Record<string, unknown>>;
}) {
  return (
    <div>
      <h3 className="eyebrow mb-2">{title}</h3>
      {references.length === 0 ? (
        <p className="text-sm text-circuit-secondary">No references recorded.</p>
      ) : (
        <ul className="space-y-2">
          {references.map((reference, index) => (
            <li
              key={`${String(reference.source ?? 'reference')}-${index}`}
              className="rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-xs"
            >
              <p className="font-mono uppercase tracking-[0.12em] text-circuit-secondary">
                {String(reference.source ?? 'Reference')}
              </p>
              <pre className="mt-1 overflow-x-auto whitespace-pre-wrap break-all font-mono text-[11px] text-circuit-text">
                {JSON.stringify(reference.data ?? reference, null, 2)}
              </pre>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}

export function DateText({ value }: { value: string | null | undefined }) {
  return <span className="font-mono text-xs text-circuit-secondary">{formatDateTime(value)}</span>;
}
