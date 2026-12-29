import { useNavigate, useSearchParams } from 'react-router-dom';
import { useState, type FormEvent } from 'react';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { Alert } from '@/components/ui/Alert';
import { CommercialError } from '@/features/commercial/components';
import {
  useCreateQuoteRequest,
  useSubmitQuoteRequest,
} from '@/features/commercial/useCommercial';

function defaultExpiry(): string {
  const date = new Date(Date.now() + 14 * 24 * 60 * 60 * 1000);
  return date.toISOString();
}

function defaultDeliveryDate(): string {
  const date = new Date(Date.now() + 21 * 24 * 60 * 60 * 1000);
  return date.toISOString().slice(0, 10);
}

export function NewQuoteRequestPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const createQuote = useCreateQuoteRequest();
  const submitQuote = useSubmitQuoteRequest();
  const [form, setForm] = useState({
    seller_organisation_id: searchParams.get('seller_organisation_id') ?? '',
    supply_listing_id: searchParams.get('supply_listing_id') ?? '',
    demand_listing_id: searchParams.get('demand_listing_id') ?? '',
    match_result_id: searchParams.get('match_result_id') ?? '',
    match_decision_id: searchParams.get('match_decision_id') ?? '',
    requested_quantity: '',
    target_price: '',
    currency: 'INR',
    delivery_terms: '',
    requested_delivery_date: defaultDeliveryDate(),
    additional_requirements: '',
    expiry_date: defaultExpiry(),
  });
  const [submitImmediately, setSubmitImmediately] = useState(true);
  const [error, setError] = useState<unknown>(null);

  const setField = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    try {
      const payload = {
        seller_organisation_id: form.seller_organisation_id,
        supply_listing_id: form.supply_listing_id,
        demand_listing_id: form.demand_listing_id,
        requested_quantity: form.requested_quantity,
        currency: form.currency,
        delivery_terms: form.delivery_terms,
        requested_delivery_date: form.requested_delivery_date,
        expiry_date: form.expiry_date,
        ...(form.match_result_id ? { match_result_id: form.match_result_id } : {}),
        ...(form.match_decision_id
          ? { match_decision_id: form.match_decision_id }
          : {}),
        ...(form.target_price ? { target_price: form.target_price } : {}),
        ...(form.additional_requirements
          ? { additional_requirements: form.additional_requirements }
          : {}),
      };
      const quote = await createQuote.mutateAsync(payload);
      if (submitImmediately) {
        await submitQuote.mutateAsync(quote.id);
      }
      navigate(`/commercial/quotes/${quote.id}/negotiation`);
    } catch (err) {
      setError(err);
    }
  };

  return (
    <Card className="p-5">
      <div className="mb-4">
        <h2 className="text-base font-semibold text-circuit-text">
          New Quote Request
        </h2>
        <p className="text-sm text-circuit-secondary">
          Reference a verified supply/demand listing pair (and optional explainable match)
          so the seller can submit structured offer revisions.
        </p>
      </div>

      <CommercialError error={error} />

      <form onSubmit={(event) => void handleSubmit(event)} className="space-y-5">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Input
            label="Seller organisation ID"
            required
            value={form.seller_organisation_id}
            onChange={(e) => setField('seller_organisation_id', e.target.value)}
            placeholder="UUID of verified seller organisation"
          />
          <Input
            label="Supply listing ID"
            required
            value={form.supply_listing_id}
            onChange={(e) => setField('supply_listing_id', e.target.value)}
            placeholder="UUID of published supply listing"
          />
          <Input
            label="Demand listing ID"
            required
            value={form.demand_listing_id}
            onChange={(e) => setField('demand_listing_id', e.target.value)}
            placeholder="UUID of buyer-owned demand listing"
          />
          <Input
            label="Match result ID (optional)"
            value={form.match_result_id}
            onChange={(e) => setField('match_result_id', e.target.value)}
          />
          <Input
            label="Match decision ID (optional)"
            value={form.match_decision_id}
            onChange={(e) => setField('match_decision_id', e.target.value)}
          />
          <Input
            label="Requested quantity"
            required
            type="number"
            step="0.0001"
            min="0.0001"
            value={form.requested_quantity}
            onChange={(e) => setField('requested_quantity', e.target.value)}
          />
          <Input
            label="Target price (optional)"
            type="number"
            step="0.01"
            min="0"
            value={form.target_price}
            onChange={(e) => setField('target_price', e.target.value)}
          />
          <Input
            label="Currency (ISO 4217)"
            required
            maxLength={3}
            value={form.currency}
            onChange={(e) => setField('currency', e.target.value.toUpperCase())}
          />
          <Input
            label="Delivery terms"
            required
            value={form.delivery_terms}
            onChange={(e) => setField('delivery_terms', e.target.value)}
            placeholder="e.g. FOB Nagpur"
          />
          <Input
            label="Requested delivery date"
            required
            type="date"
            value={form.requested_delivery_date}
            onChange={(e) => setField('requested_delivery_date', e.target.value)}
          />
          <Input
            label="Quote request expiry (UTC)"
            required
            type="datetime-local"
            value={form.expiry_date.slice(0, 16)}
            onChange={(e) =>
              setField(
                'expiry_date',
                e.target.value ? new Date(e.target.value).toISOString() : '',
              )
            }
          />
        </div>

        <Textarea
          label="Additional requirements (optional)"
          value={form.additional_requirements}
          onChange={(e) => setField('additional_requirements', e.target.value)}
        />

        <label className="flex items-center gap-2 text-sm text-circuit-text">
          <input
            type="checkbox"
            checked={submitImmediately}
            onChange={(e) => setSubmitImmediately(e.target.checked)}
            className="h-4 w-4 accent-circuit-primary"
          />
          Submit the quote request to the seller immediately
        </label>

        {form.expiry_date && new Date(form.expiry_date).getTime() <= Date.now() ? (
          <Alert variant="warning" title="Expiry in the past">
            Choose an expiry date in the future; otherwise the quote request will be
            immediately eligible for expiry processing.
          </Alert>
        ) : null}

        <div className="flex items-center gap-2">
          <Button
            type="submit"
            variant="primary"
            isLoading={createQuote.isPending || submitQuote.isPending}
          >
            Create Quote Request
          </Button>
          <Button
            type="button"
            variant="ghost"
            onClick={() => navigate('/commercial/quotes/sent')}
          >
            Cancel
          </Button>
        </div>
      </form>
    </Card>
  );
}
