import { FilePlus2, GitCompare, Inbox, MessagesSquare } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import { DateText, QuoteStatusBadge } from '@/features/commercial/components';
import { formatMoney } from '@/features/commercial/types';
import { useQuoteInbox } from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function QuoteRequestInboxPage() {
  const [status, setStatus] = useState('');
  const { data, isLoading, error, refetch } = useQuoteInbox(
    status ? { status } : undefined,
  );
  const items = data?.items ?? [];

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Quote Request Inbox
          </h2>
          <p className="text-sm text-circuit-secondary">
            Verified buyer requests addressed to your organisation.
          </p>
        </div>
        <div className="w-48">
          <Select
            aria-label="Filter by status"
            value={status}
            onValueChange={setStatus}
          >
            <option value="">All statuses</option>
            <option value="SUBMITTED">Submitted</option>
            <option value="AWARDED">Awarded</option>
            <option value="EXPIRED">Expired</option>
            <option value="CANCELLED">Cancelled</option>
          </Select>
        </div>
      </div>

      {isLoading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Inbox}
          title="No incoming quote requests"
          description="Quote requests from verified buyers matching your published supply listings will appear here."
        />
      ) : (
        <div className="space-y-3">
          {items.map((quote) => (
            <Card key={quote.id} className="p-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono text-xs text-circuit-secondary">
                      {quote.id.slice(0, 8)}
                    </span>
                    <QuoteStatusBadge status={quote.status} />
                    <span className="eyebrow">{quote.delivery_terms}</span>
                  </div>
                  <p className="text-sm text-circuit-text">
                    Requested quantity:{' '}
                    <span className="font-mono font-semibold">
                      {quote.requested_quantity}
                    </span>{' '}
                    · Target:{' '}
                    <span className="font-mono">
                      {formatMoney(quote.target_price, quote.currency)}
                    </span>
                  </p>
                  <p className="text-xs text-circuit-secondary">
                    Delivery date: {quote.requested_delivery_date} · Expires{' '}
                    <DateText value={quote.expiry_date} />
                  </p>
                </div>
                <div className="flex flex-wrap items-center gap-2">
                  {quote.status === 'SUBMITTED' ? (
                    <Link to={`/commercial/quotes/${quote.id}/offers/new`}>
                      <Button variant="primary" size="sm">
                        <FilePlus2 className="mr-1.5 h-4 w-4" />
                        Compose Offer
                      </Button>
                    </Link>
                  ) : (
                    <Button variant="primary" size="sm" disabled>
                      <FilePlus2 className="mr-1.5 h-4 w-4" />
                      Compose Offer
                    </Button>
                  )}
                  <Link to={`/commercial/quotes/${quote.id}/negotiation`}>
                    <Button variant="secondary" size="sm">
                      <MessagesSquare className="mr-1.5 h-4 w-4" />
                      Negotiation
                    </Button>
                  </Link>
                  <Link to={`/commercial/quotes/${quote.id}/compare`}>
                    <Button variant="ghost" size="sm">
                      <GitCompare className="mr-1.5 h-4 w-4" />
                      Compare
                    </Button>
                  </Link>
                </div>
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
