import { Check, FilePlus2, GitCompare, X, XCircle } from 'lucide-react';
import { useState } from 'react';
import { Link, useNavigate, useParams } from 'react-router-dom';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import {
  CommercialError,
  DateText,
  OfferStatusBadge,
  PriceBreakdown,
  QuoteStatusBadge,
} from '@/features/commercial/components';
import { formatMoney } from '@/features/commercial/types';
import {
  useAcceptOffer,
  useQuoteOffers,
  useQuoteRequest,
  useRejectOffer,
  useSubmitOffer,
  useWithdrawOffer,
} from '@/features/commercial/useCommercial';
import { getApiError } from '@/utils/apiError';

export function NegotiationHistoryPage() {
  const { quoteRequestId = '' } = useParams();
  const navigate = useNavigate();
  const { data: quote, isLoading: quoteLoading, error: quoteError, refetch: refetchQuote } =
    useQuoteRequest(quoteRequestId);
  const { data: offers = [], isLoading: offersLoading, error: offersError, refetch: refetchOffers } =
    useQuoteOffers(quoteRequestId);
  const acceptOffer = useAcceptOffer();
  const rejectOffer = useRejectOffer();
  const withdrawOffer = useWithdrawOffer();
  const submitOffer = useSubmitOffer();
  const [error, setError] = useState<unknown>(null);
  const [busyOfferId, setBusyOfferId] = useState<string | null>(null);

  const runAction = async (offerId: string, action: () => Promise<unknown>) => {
    setError(null);
    setBusyOfferId(offerId);
    try {
      await action();
    } catch (err) {
      setError(err);
    } finally {
      setBusyOfferId(null);
    }
  };

  if (quoteLoading || offersLoading) return <LoadingState />;
  if (quoteError) {
    return (
      <ErrorState
        message={getApiError(quoteError).message}
        onRetry={() => void refetchQuote()}
      />
    );
  }
  if (offersError) {
    return (
      <ErrorState
        message={getApiError(offersError).message}
        onRetry={() => void refetchOffers()}
      />
    );
  }
  if (!quote) {
    return <EmptyState title="Quote request not found" description="No quote request matches this ID." />;
  }

  const sortedOffers = [...offers].sort(
    (a, b) => a.revision_number - b.revision_number,
  );

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            Negotiation History
          </h2>
          <p className="text-sm text-circuit-secondary">
            Append-only record of every offer revision for quote{' '}
            <span className="font-mono">{quote.id.slice(0, 8)}</span>.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <QuoteStatusBadge status={quote.status} />
          <Link to={`/commercial/quotes/${quote.id}/compare`}>
            <Button variant="secondary" size="sm">
              <GitCompare className="mr-1.5 h-4 w-4" />
              Compare Offers
            </Button>
          </Link>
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
        </div>
      </div>

      <Card className="p-4 text-sm">
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          <div>
            <p className="eyebrow">Requested quantity</p>
            <p className="font-mono text-circuit-text">{quote.requested_quantity}</p>
          </div>
          <div>
            <p className="eyebrow">Target price</p>
            <p className="font-mono text-circuit-text">
              {formatMoney(quote.target_price, quote.currency)}
            </p>
          </div>
          <div>
            <p className="eyebrow">Delivery terms</p>
            <p className="font-mono text-circuit-text">{quote.delivery_terms}</p>
          </div>
          <div>
            <p className="eyebrow">Requested delivery</p>
            <p className="font-mono text-circuit-text">{quote.requested_delivery_date}</p>
          </div>
        </div>
        {quote.additional_requirements ? (
          <p className="mt-3 border-t border-circuit-border pt-3 text-xs text-circuit-secondary">
            Requirements: {quote.additional_requirements}
          </p>
        ) : null}
        <p className="mt-2 text-xs text-circuit-secondary">
          Expires <DateText value={quote.expiry_date} />
        </p>
      </Card>

      <CommercialError error={error} />

      {sortedOffers.length === 0 ? (
        <EmptyState
          icon={FilePlus2}
          title="No offer revisions yet"
          description="The seller has not submitted an offer for this quote request."
        />
      ) : (
        <div className="space-y-3">
          {sortedOffers.map((offer) => (
            <Card key={offer.id} className="p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="eyebrow">Revision #{offer.revision_number}</span>
                  <OfferStatusBadge status={offer.status} />
                  {offer.supersedes_revision_id ? (
                    <span className="font-mono text-xs text-circuit-secondary">
                      supersedes {offer.supersedes_revision_id.slice(0, 8)}
                    </span>
                  ) : null}
                </div>
                <DateText value={offer.created_at} />
              </div>

              <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                <PriceBreakdown
                  breakdown={{
                    material_price: offer.material_price,
                    freight: offer.freight,
                    handling: offer.handling,
                    taxes: offer.taxes,
                    supplier_contribution: offer.supplier_contribution,
                    total_estimated_price: offer.total_estimated_price,
                    currency: offer.currency,
                  }}
                />
                <div className="space-y-2 text-sm">
                  <p>
                    <span className="text-circuit-secondary">Quantity: </span>
                    <span className="font-mono">
                      {offer.quantity} {offer.unit}
                    </span>
                  </p>
                  <p>
                    <span className="text-circuit-secondary">Delivery: </span>
                    <span className="font-mono">{offer.delivery_terms ?? '—'}</span>
                  </p>
                  <p>
                    <span className="text-circuit-secondary">Validity: </span>
                    <span className="font-mono">
                      {offer.validity_days ? `${offer.validity_days} days` : '—'}
                    </span>
                  </p>
                  <p>
                    <span className="text-circuit-secondary">Expires: </span>
                    <DateText value={offer.expires_at} />
                  </p>
                  {offer.additional_conditions ? (
                    <p className="text-xs text-circuit-secondary">
                      Conditions: {offer.additional_conditions}
                    </p>
                  ) : null}
                </div>
              </div>

              <div className="mt-4 flex flex-wrap items-center gap-2 border-t border-circuit-border pt-3">
                {offer.status === 'DRAFT' && (
                  <Button
                    size="sm"
                    variant="primary"
                    isLoading={busyOfferId === offer.id && submitOffer.isPending}
                    onClick={() =>
                      void runAction(offer.id, () =>
                        submitOffer.mutateAsync({
                          quoteRequestId,
                          offerId: offer.id,
                        }),
                      )
                    }
                  >
                    <Check className="mr-1.5 h-4 w-4" />
                    Submit Offer
                  </Button>
                )}
                {offer.status === 'SUBMITTED' && (
                  <>
                    <Button
                      size="sm"
                      variant="primary"
                      isLoading={busyOfferId === offer.id && acceptOffer.isPending}
                      onClick={() =>
                        void runAction(offer.id, async () => {
                          const order = await acceptOffer.mutateAsync({
                            quoteRequestId,
                            offerId: offer.id,
                          });
                          navigate(`/commercial/orders/${order.id}`);
                        })
                      }
                    >
                      <Check className="mr-1.5 h-4 w-4" />
                      Accept &amp; Create Order
                    </Button>
                    <Button
                      size="sm"
                      variant="outline"
                      disabled={busyOfferId === offer.id}
                      onClick={() =>
                        void runAction(offer.id, () =>
                          rejectOffer.mutateAsync({ quoteRequestId, offerId: offer.id }),
                        )
                      }
                    >
                      <X className="mr-1.5 h-4 w-4" />
                      Reject
                    </Button>
                    <Button
                      size="sm"
                      variant="ghost"
                      disabled={busyOfferId === offer.id}
                      onClick={() =>
                        void runAction(offer.id, () =>
                          withdrawOffer.mutateAsync({ quoteRequestId, offerId: offer.id }),
                        )
                      }
                    >
                      <XCircle className="mr-1.5 h-4 w-4" />
                      Withdraw
                    </Button>
                    <Link
                      to={`/commercial/quotes/${quoteRequestId}/offers/new?counteroffer=${offer.id}`}
                    >
                      <Button size="sm" variant="secondary">
                        <FilePlus2 className="mr-1.5 h-4 w-4" />
                        Counteroffer
                      </Button>
                    </Link>
                  </>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
