import { ArrowLeft, FileCheck2 } from 'lucide-react';
import { useEffect, useState, type FormEvent } from 'react';
import { Link, useNavigate, useParams, useSearchParams } from 'react-router-dom';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import { CommercialError } from '@/features/commercial/components';
import { offerTotal } from '@/features/commercial/types';
import type { QuantityUnit } from '@/types/listing';
import {
  useCounteroffer,
  useCreateOffer,
  useQuoteOffers,
  useQuoteRequest,
  useSubmitOffer,
} from '@/features/commercial/useCommercial';

const UNITS: QuantityUnit[] = ['TONNE', 'KG', 'CUBIC_METER', 'LITRE', 'BAG', 'OTHER'];

export function OfferComposerPage() {
  const { quoteRequestId = '' } = useParams();
  const [searchParams] = useSearchParams();
  const counterofferOf = searchParams.get('counteroffer');
  const navigate = useNavigate();
  const { data: quote, isLoading: quoteLoading, error: quoteError } =
    useQuoteRequest(quoteRequestId);
  const { data: offers = [] } = useQuoteOffers(quoteRequestId);
  const createOffer = useCreateOffer();
  const submitOffer = useSubmitOffer();
  const counteroffer = useCounteroffer();

  const baseOffer = counterofferOf
    ? offers.find((offer) => offer.id === counterofferOf)
    : undefined;
  const latestOffer = baseOffer ?? offers[0];

  const [form, setForm] = useState({
    material_price: '0.00',
    quantity: '',
    unit: 'TONNE' as QuantityUnit,
    freight: '0.00',
    handling: '0.00',
    taxes: '0.00',
    supplier_contribution: '0.00',
    currency: 'INR',
    delivery_terms: '',
    validity_days: '7',
    additional_conditions: '',
  });
  const [submitImmediately, setSubmitImmediately] = useState(true);
  const [error, setError] = useState<unknown>(null);

  useEffect(() => {
    if (quote && !baseOffer) {
      setForm((current) => ({
        ...current,
        quantity: current.quantity || quote.requested_quantity,
        currency: quote.currency || current.currency,
        delivery_terms: current.delivery_terms || quote.delivery_terms,
      }));
    }
  }, [quote, baseOffer]);

  useEffect(() => {
    if (baseOffer) {
      setForm({
        material_price: String(baseOffer.material_price),
        quantity: String(baseOffer.quantity),
        unit: baseOffer.unit,
        freight: String(baseOffer.freight),
        handling: String(baseOffer.handling),
        taxes: String(baseOffer.taxes),
        supplier_contribution: String(baseOffer.supplier_contribution),
        currency: baseOffer.currency,
        delivery_terms: baseOffer.delivery_terms ?? '',
        validity_days: String(baseOffer.validity_days ?? 7),
        additional_conditions: baseOffer.additional_conditions ?? '',
      });
    }
  }, [baseOffer]);

  const setField = (field: keyof typeof form, value: string) => {
    setForm((current) => ({ ...current, [field]: value }));
  };

  const total = offerTotal(form);

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    const numericFields = {
      material_price: form.material_price,
      freight: form.freight,
      handling: form.handling,
      taxes: form.taxes,
      supplier_contribution: form.supplier_contribution,
    };
    const commonFields = {
      quantity: form.quantity,
      unit: form.unit,
      currency: form.currency,
      delivery_terms: form.delivery_terms || undefined,
      validity_days: form.validity_days ? Number(form.validity_days) : undefined,
      additional_conditions: form.additional_conditions || undefined,
    };

    try {
      if (counterofferOf) {
        await counteroffer.mutateAsync({
          quoteRequestId,
          offerId: counterofferOf,
          payload: {
            ...numericFields,
            ...commonFields,
            total_estimated_price: total,
          },
        });
        navigate(`/commercial/quotes/${quoteRequestId}/negotiation`);
        return;
      }

      const offer = await createOffer.mutateAsync({
        quoteRequestId,
        payload: {
          ...numericFields,
          ...commonFields,
          total_estimated_price: total,
        },
      });
      if (submitImmediately) {
        await submitOffer.mutateAsync({ quoteRequestId, offerId: offer.id });
      }
      navigate(`/commercial/quotes/${quoteRequestId}/negotiation`);
    } catch (err) {
      setError(err);
    }
  };

  const isPending =
    createOffer.isPending || submitOffer.isPending || counteroffer.isPending;

  return (
    <div className="space-y-4">
      <div className="flex items-center justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold text-circuit-text">
            {counterofferOf ? 'Issue Counteroffer' : 'Offer Composer'}
          </h2>
          <p className="text-sm text-circuit-secondary">
            {counterofferOf
              ? 'Creates a new submitted revision and preserves all prior offer revisions.'
              : 'Build a structured, itemised offer for this quote request. Every revision is append-only.'}
          </p>
        </div>
        <Link to={`/commercial/quotes/${quoteRequestId}/negotiation`}>
          <Button variant="ghost" size="sm">
            <ArrowLeft className="mr-1.5 h-4 w-4" />
            Back to Negotiation
          </Button>
        </Link>
      </div>

      {quoteLoading ? (
        <Card className="p-5 text-sm text-circuit-secondary">Loading quote request…</Card>
      ) : quoteError ? (
        <CommercialError error={quoteError} />
      ) : quote ? (
        <Card className="p-5">
          <div className="mb-4 rounded-lg border border-circuit-border bg-circuit-surface px-3 py-2 text-xs text-circuit-secondary">
            Quote <span className="font-mono">{quote.id.slice(0, 8)}</span> ·
            Requested quantity{' '}
            <span className="font-mono">{quote.requested_quantity}</span> ·
            Delivery <span className="font-mono">{quote.delivery_terms}</span> ·
            Target{' '}
            <span className="font-mono">
              {quote.target_price ?? 'Unspecified'} {quote.currency}
            </span>
            {latestOffer ? ` · Base revision #${latestOffer.revision_number}` : ''}
          </div>

          <CommercialError error={error} />

          <form onSubmit={(event) => void handleSubmit(event)} className="space-y-5">
            <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
              <Input
                label="Material price"
                type="number"
                step="0.01"
                min="0"
                required
                value={form.material_price}
                onChange={(e) => setField('material_price', e.target.value)}
              />
              <Input
                label="Quantity"
                type="number"
                step="0.0001"
                min="0.0001"
                required
                value={form.quantity}
                onChange={(e) => setField('quantity', e.target.value)}
              />
              <div>
                <label className="field-label" htmlFor="offer-unit">
                  Unit
                </label>
                <Select
                  id="offer-unit"
                  value={form.unit}
                  onValueChange={(value) => setField('unit', value as QuantityUnit)}
                >
                  {UNITS.map((unit) => (
                    <option key={unit} value={unit}>
                      {unit}
                    </option>
                  ))}
                </Select>
              </div>
              <Input
                label="Freight"
                type="number"
                step="0.01"
                min="0"
                value={form.freight}
                onChange={(e) => setField('freight', e.target.value)}
              />
              <Input
                label="Handling"
                type="number"
                step="0.01"
                min="0"
                value={form.handling}
                onChange={(e) => setField('handling', e.target.value)}
              />
              <Input
                label="Taxes"
                type="number"
                step="0.01"
                min="0"
                value={form.taxes}
                onChange={(e) => setField('taxes', e.target.value)}
              />
              <Input
                label="Supplier contribution"
                type="number"
                step="0.01"
                min="0"
                value={form.supplier_contribution}
                onChange={(e) => setField('supplier_contribution', e.target.value)}
              />
              <Input
                label="Currency (ISO 4217)"
                required
                maxLength={3}
                value={form.currency}
                onChange={(e) => setField('currency', e.target.value.toUpperCase())}
              />
              <Input
                label="Validity (days)"
                type="number"
                min="1"
                value={form.validity_days}
                onChange={(e) => setField('validity_days', e.target.value)}
              />
              <div className="md:col-span-2">
                <Input
                  label="Delivery terms"
                  value={form.delivery_terms}
                  onChange={(e) => setField('delivery_terms', e.target.value)}
                  placeholder="e.g. FOB Nagpur"
                />
              </div>
            </div>

            <Textarea
              label="Additional conditions (optional)"
              value={form.additional_conditions}
              onChange={(e) => setField('additional_conditions', e.target.value)}
            />

            <Alert variant="info" title={`Total estimated price: ${total} ${form.currency}`}>
              Derived as material price + freight + handling + taxes − supplier contribution.
              This breakdown is frozen into the order if the buyer accepts.
            </Alert>

            {!counterofferOf && (
              <label className="flex items-center gap-2 text-sm text-circuit-text">
                <input
                  type="checkbox"
                  checked={submitImmediately}
                  onChange={(e) => setSubmitImmediately(e.target.checked)}
                  className="h-4 w-4 accent-circuit-primary"
                />
                Submit the offer to the buyer immediately
              </label>
            )}

            <div className="flex items-center gap-2">
              <Button type="submit" variant="primary" isLoading={isPending}>
                <FileCheck2 className="mr-1.5 h-4 w-4" />
                {counterofferOf ? 'Issue Counteroffer' : 'Create Offer'}
              </Button>
              <Link to={`/commercial/quotes/${quoteRequestId}/negotiation`}>
                <Button type="button" variant="ghost">
                  Cancel
                </Button>
              </Link>
            </div>
          </form>
        </Card>
      ) : null}
    </div>
  );
}
