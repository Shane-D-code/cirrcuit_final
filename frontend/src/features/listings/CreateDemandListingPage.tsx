import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useCreateDemandListing } from '@/hooks/useListings';
import { getApiError, extractFieldErrors } from '@/utils/apiError';
import { Alert } from '@/components/ui/Alert';
import type {
  DemandListingCreateInput,
  QuantityUnit,
  SupplyFrequency,
} from '@/types/listing';

const UNIT_OPTIONS: { value: QuantityUnit; label: string }[] = [
  { value: 'TONNE', label: 'Tonnes' },
  { value: 'KG', label: 'Kilograms' },
  { value: 'CUBIC_METER', label: 'Cubic Meters' },
  { value: 'LITRE', label: 'Litres' },
  { value: 'BAG', label: 'Bags' },
  { value: 'OTHER', label: 'Other' },
];

const FREQUENCY_OPTIONS: { value: SupplyFrequency; label: string }[] = [
  { value: 'ONE_OFF', label: 'One-off' },
  { value: 'DAILY', label: 'Daily' },
  { value: 'WEEKLY', label: 'Weekly' },
  { value: 'MONTHLY', label: 'Monthly' },
  { value: 'QUARTERLY', label: 'Quarterly' },
  { value: 'OTHER', label: 'Other' },
];

export function CreateDemandListingPage() {
  const navigate = useNavigate();
  const createDemandListing = useCreateDemandListing();
  const [formData, setFormData] = useState<DemandListingCreateInput>({
    material_concept_id: '',
    required_quantity: '',
    quantity_unit: 'TONNE',
    delivery_location: '',
    target_delivery_date: '',
    delivery_frequency: 'ONE_OFF',
    currency: 'INR',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [apiError, setApiError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    setApiError(null);
    const nextErrors: Record<string, string> = {};

    if (!formData.material_concept_id) {
      nextErrors.material_concept_id = 'Material concept is required';
    }
    if (!formData.required_quantity || parseFloat(formData.required_quantity) <= 0) {
      nextErrors.required_quantity = 'Valid quantity is required';
    }
    if (!formData.delivery_location) {
      nextErrors.delivery_location = 'Delivery location is required';
    }
    if (!formData.target_delivery_date) {
      nextErrors.target_delivery_date = 'Target delivery date is required';
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    createDemandListing.mutate(formData, {
      onSuccess: () => {
        navigate('/exchange/my-listings');
      },
      onError: (error) => {
        const parsed = getApiError(error);
        setApiError(parsed.message);
        setErrors(extractFieldErrors(parsed));
      },
    });
  };

  return (
    <PageContainer className="max-w-2xl space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Create Demand Listing"
        description={
          "Publish a demand listing for material your organisation needs. Specify your application, required properties, quantity, and delivery location."
        }
      />

      <form onSubmit={handleSubmit} className="space-y-6">
        {apiError && <Alert variant="error">{apiError}</Alert>}
        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Material & Application
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Material Concept *
              </label>
              <Input
                placeholder="Material Concept ID"
                value={formData.material_concept_id}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, material_concept_id: e.target.value }))
                }
              />
              {errors.material_concept_id && (
                <p className="text-xs text-circuit-error">{errors.material_concept_id}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Intended Application ID
              </label>
              <Input
                placeholder="Application ID (optional)"
                value={formData.intended_application_id ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    intended_application_id: e.target.value || null,
                  }))
                }
              />
            </div>
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Listing Description / Application Details
            </label>
            <Textarea
              placeholder="Describe your intended application for this material..."
              value={formData.listing_description ?? ''}
              onChange={(e) =>
                setFormData((f) => ({
                  ...f,
                  listing_description: e.target.value || null,
                }))
              }
            />
          </div>
        </Card>

        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Quantity & Delivery
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Required Quantity *
              </label>
              <Input
                type="number"
                placeholder="0"
                value={formData.required_quantity}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, required_quantity: e.target.value }))
                }
              />
              {errors.required_quantity && (
                <p className="text-xs text-circuit-error">{errors.required_quantity}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Unit
              </label>
              <Select
                value={formData.quantity_unit}
                onValueChange={(v) =>
                  setFormData((f) => ({ ...f, quantity_unit: v as QuantityUnit }))
                }
              >
                {UNIT_OPTIONS.map((o) => (
                  <Select.Option key={o.value} value={o.value}>
                    {o.label}
                  </Select.Option>
                ))}
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Min Quantity
              </label>
              <Input
                type="number"
                placeholder="0"
                value={formData.minimum_quantity ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    minimum_quantity: e.target.value || null,
                  }))
                }
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Max Quantity
              </label>
              <Input
                type="number"
                placeholder="0"
                value={formData.maximum_quantity ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    maximum_quantity: e.target.value || null,
                  }))
                }
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Delivery Location *
              </label>
              <Input
                placeholder="Delivery location"
                value={formData.delivery_location}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, delivery_location: e.target.value }))
                }
              />
              {errors.delivery_location && (
                <p className="text-xs text-circuit-error">{errors.delivery_location}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Target Delivery Date *
              </label>
              <Input
                type="date"
                value={formData.target_delivery_date}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    target_delivery_date: e.target.value,
                  }))
                }
              />
              {errors.target_delivery_date && (
                <p className="text-xs text-circuit-error">{errors.target_delivery_date}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Frequency
              </label>
              <Select
                value={formData.delivery_frequency}
                onValueChange={(v) =>
                  setFormData((f) => ({
                    ...f,
                    delivery_frequency: v as SupplyFrequency,
                  }))
                }
              >
                {FREQUENCY_OPTIONS.map((o) => (
                  <Select.Option key={o.value} value={o.value}>
                    {o.label}
                  </Select.Option>
                ))}
              </Select>
            </div>
          </div>
        </Card>

        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Pricing & Compliance
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Target Price
              </label>
              <Input
                type="number"
                placeholder="0.00"
                value={formData.target_price ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, target_price: e.target.value || null }))
                }
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Currency
              </label>
              <Input
                placeholder="INR"
                value={formData.currency}
                onChange={(e) => setFormData((f) => ({ ...f, currency: e.target.value }))}
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Required Permits / Compliance
              </label>
              <Input
                placeholder="e.g. ENVIRONMENTAL_PERMIT"
                value={formData.required_permits_or_compliance?.join(', ') ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    required_permits_or_compliance:
                      e.target.value
                        ? e.target.value.split(',').map((s) => s.trim())
                        : null,
                  }))
                }
              />
            </div>
          </div>
        </Card>

        <div className="flex items-center justify-between">
          <Button
            type="button"
            variant="outline"
            onClick={() => navigate('/exchange/demand')}
          >
            Cancel
          </Button>
          <Button type="submit" isLoading={createDemandListing.isPending}>
            Create Demand Listing
          </Button>
        </div>
      </form>
    </PageContainer>
  );
}
