import { ArrowLeft, GitCompare } from 'lucide-react';
import { useEffect, useMemo, useState, type ReactNode } from 'react';
import { Link, useParams } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import {
  DateText,
  OfferStatusBadge,
} from '@/features/commercial/components';
import { formatMoney } from '@/features/commercial/types';
import type { OfferRevision } from '@/features/commercial/types';
import { useQuoteOffers, useQuoteRequest } from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

function comparisonRows(
  offer: OfferRevision,
  bestTotal: number | null,
): Array<{ label: string; value: ReactNode; highlight?: boolean }> {
  const total = Number(offer.total_estimated_price);
  return [
    { label: 'Status', value: <OfferStatusBadge status={offer.status} /> },
    { label: 'Material price', value: formatMoney(offer.material_price, offer.currency) },
    { label: 'Freight', value: formatMoney(offer.freight, offer.currency) },
    { label: 'Handling', value: formatMoney(offer.handling, offer.currency) },
    { label: 'Taxes', value: formatMoney(offer.taxes, offer.currency) },
    {
      label: 'Supplier contribution',
      value: formatMoney(offer.supplier_contribution, offer.currency),
    },
    {
      label: 'Total estimated price',
      value: formatMoney(offer.total_estimated_price, offer.currency),
      highlight: bestTotal !== null && total === bestTotal,
    },
    { label: 'Quantity', value: `${offer.quantity} ${offer.unit}` },
    { label: 'Currency', value: offer.currency },
    { label: 'Delivery terms', value: offer.delivery_terms ?? '—' },
    {
      label: 'Validity',
      value: offer.validity_days ? `${offer.validity_days} days` : '—',
    },
    { label: 'Expires', value: <DateText value={offer.expires_at} /> },
    { label: 'Conditions', value: offer.additional_conditions ?? '—' },
    { label: 'Created', value: <DateText value={offer.created_at} /> },
  ];
}

export function OfferComparisonPage() {
  const { quoteRequestId = '' } = useParams();
  const {
    data: quote,
    isLoading: quoteLoading,
    error: quoteError,
  } = useQuoteRequest(quoteRequestId);
  const {
    data: offers = [],
    isLoading: offersLoading,
    error: offersError,
  } = useQuoteOffers(quoteRequestId);
  const sortedOffers = useMemo(
    () => [...offers].sort((a, b) => a.revision_number - b.revision_number),
    [offers],
  );
  const [selectedIds, setSelectedIds] = useState<string[]>([]);

  useEffect(() => {
    const eligible = sortedOffers.filter(
      (offer) => offer.status === 'SUBMITTED' || offer.status === 'ACCEPTED',
    );
    const defaults = (eligible.length > 0 ? eligible : sortedOffers).slice(0, 3);
    setSelectedIds(defaults.map((offer) => offer.id));
  }, [sortedOffers]);

  if (quoteLoading || offersLoading) return <LoadingState />;
  if (quoteError || offersError) {
    return (
      <ErrorState
        message={getApiError(quoteError ?? offersError).message}
      />
    );
  }
  if (!quote) {
    return (
      <EmptyState
        title="Quote request not found"
        description="No quote request matches this ID."
      />
    );
  }

  const selected = sortedOffers.filter((offer) => selectedIds.includes(offer.id));
  const eligibleTotals = selected
    .filter((offer) => offer.status === 'SUBMITTED' || offer.status === 'ACCEPTED')
    .map((offer) => Number(offer.total_estimated_price));
  const bestTotal = eligibleTotals.length > 0 ? Math.min(...eligibleTotals) : null;

  const toggle = (id: string) => {
    setSelectedIds((current) =>
      current.includes(id)
        ? current.filter((existing) => existing !== id)
        : current.length < 4
          ? [...current, id]
          : current,
    );
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Offer Comparison
          </h2>
          <p className="text-sm text-circuit-secondary">
            Compare up to four offer revisions side by side before accepting.
          </p>
        </div>
        <Link to={`/commercial/quotes/${quoteRequestId}/negotiation`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Negotiation History
          </Button>
        </Link>
      </div>

      {sortedOffers.length === 0 ? (
        <EmptyState
          icon={GitCompare}
          title="Nothing to compare"
          description="Offer revisions will appear here once the seller responds."
        />
      ) : (
        <>
          <Card className="p-4">
            <p className="eyebrow mb-2">Select revisions to compare</p>
            <div className="flex flex-wrap gap-2">
              {sortedOffers.map((offer) => (
                <label
                  key={offer.id}
                  className="flex items-center gap-2 rounded-lg border border-circuit-border bg-circuit-surface px-3 py-1.5 text-sm"
                >
                  <input
                    type="checkbox"
                    checked={selectedIds.includes(offer.id)}
                    onChange={() => toggle(offer.id)}
                    className="h-4 w-4 accent-circuit-primary"
                  />
                  <span className="font-mono">Revision #{offer.revision_number}</span>
                  <OfferStatusBadge status={offer.status} />
                </label>
              ))}
            </div>
          </Card>

          {selected.length === 0 ? (
            <EmptyState
              icon={GitCompare}
              title="No revisions selected"
              description="Choose at least one offer revision to compare."
              compact
            />
          ) : (
            <Card className="overflow-x-auto">
              <table className="w-full min-w-[600px] border-collapse text-sm">
                <thead>
                  <tr className="border-b border-circuit-border bg-circuit-surface">
                    <th className="px-4 py-3 text-left eyebrow">Term</th>
                    {selected.map((offer) => (
                      <th key={offer.id} className="px-4 py-3 text-left eyebrow">
                        Revision #{offer.revision_number}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-circuit-border">
                  {comparisonRows(selected[0], bestTotal).map((row, rowIndex) => (
                    <tr key={row.label}>
                      <th className="px-4 py-2.5 text-left font-medium text-circuit-secondary">
                        {row.label}
                      </th>
                      {selected.map((offer) => {
                        const cell = comparisonRows(offer, bestTotal)[rowIndex];
                        return (
                          <td
                            key={offer.id}
                            className={`px-4 py-2.5 font-mono text-circuit-text ${cell.highlight ? 'bg-circuit-accent/15 font-semibold' : ''}`}
                          >
                            {cell.value}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </Card>
          )}
        </>
      )}
    </div>
  );
}
