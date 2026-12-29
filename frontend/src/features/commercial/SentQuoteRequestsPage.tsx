import { GitCompare, MessagesSquare, Send, XCircle } from 'lucide-react';
import { useState } from 'react';
import { Link } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Select } from '@/components/ui/Select';
import {
  CommercialError,
  DateText,
  QuoteStatusBadge,
} from '@/features/commercial/components';
import { formatMoney } from '@/features/commercial/types';
import {
  useCancelQuoteRequest,
  useSentQuotes,
  useSubmitQuoteRequest,
} from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function SentQuoteRequestsPage() {
  const [status, setStatus] = useState('');
  const { data, isLoading, error, refetch } = useSentQuotes(
    status ? { status } : undefined,
  );
  const submitQuote = useSubmitQuoteRequest();
  const cancelQuote = useCancelQuoteRequest();
  const [actionError, setActionError] = useState<unknown>(null);
  const items = data?.items ?? [];

  const runAction = async (action: () => Promise<unknown>) => {
    setActionError(null);
    try {
      await action();
    } catch (err) {
      setActionError(err);
    }
  };

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Sent Quote Requests
          </h2>
          <p className="text-sm text-circuit-secondary">
            Quote requests issued from your buyer organisation to verified sellers.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Link to="/commercial/quotes/new">
            <Button variant="primary" size="sm">
              New Quote Request
            </Button>
          </Link>
          <div className="w-48">
            <Select
              aria-label="Filter by status"
              value={status}
              onValueChange={setStatus}
            >
              <option value="">All statuses</option>
              <option value="DRAFT">Draft</option>
              <option value="SUBMITTED">Submitted</option>
              <option value="AWARDED">Awarded</option>
              <option value="EXPIRED">Expired</option>
              <option value="CANCELLED">Cancelled</option>
            </Select>
          </div>
        </div>
      </div>

      <CommercialError error={actionError} />

      {isLoading ? (
        <LoadingState />
      ) : error ? (
        <ErrorState message={getApiError(error).message} onRetry={() => void refetch()} />
      ) : items.length === 0 ? (
        <EmptyState
          icon={Send}
          title="No quote requests sent yet"
          description="Create a quote request from a published supply/demand listing pair to start structured negotiation."
          action={
            <Link to="/commercial/quotes/new">
              <Button variant="primary" size="sm">
                New Quote Request
              </Button>
            </Link>
          }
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
                    Quantity:{' '}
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
                  {quote.status === 'DRAFT' && (
                    <>
                      <Button
                        variant="primary"
                        size="sm"
                        isLoading={submitQuote.isPending}
                        onClick={() =>
                          void runAction(() =>
                            submitQuote.mutateAsync(quote.id),
                          )
                        }
                      >
                        <Send className="mr-1.5 h-4 w-4" />
                        Submit
                      </Button>
                      <Button
                        variant="outline"
                        size="sm"
                        disabled={cancelQuote.isPending}
                        onClick={() =>
                          void runAction(() =>
                            cancelQuote.mutateAsync({ quoteRequestId: quote.id }),
                          )
                        }
                      >
                        <XCircle className="mr-1.5 h-4 w-4" />
                        Cancel
                      </Button>
                    </>
                  )}
                  {quote.status === 'SUBMITTED' && (
                    <Button
                      variant="outline"
                      size="sm"
                      disabled={cancelQuote.isPending}
                      onClick={() =>
                        void runAction(() =>
                          cancelQuote.mutateAsync({ quoteRequestId: quote.id }),
                        )
                      }
                    >
                      <XCircle className="mr-1.5 h-4 w-4" />
                      Cancel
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
