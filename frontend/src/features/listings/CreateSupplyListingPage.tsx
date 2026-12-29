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
import { useCreateSupplyListing } from '@/hooks/useListings';
import { getApiError, extractFieldErrors } from '@/utils/apiError';
import { Alert } from '@/components/ui/Alert';
import type {
  SupplyListingCreateInput,
  QuantityUnit,
  SupplyFrequency,
  PhysicalForm,
  PricingType,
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

const FORM_OPTIONS: { value: PhysicalForm; label: string }[] = [
  { value: 'POWDER', label: 'Powder' },
  { value: 'GRANULAR', label: 'Granular' },
  { value: 'SLURRY', label: 'Slurry' },
  { value: 'LIQUID', label: 'Liquid' },
  { value: 'BULK', label: 'Bulk' },
  { value: 'BAGGED', label: 'Bagged' },
  { value: 'OTHER', label: 'Other' },
];

const PRICING_OPTIONS: { value: PricingType; label: string }[] = [
  { value: 'POA', label: 'Price on Application' },
  { value: 'FIXED', label: 'Fixed Price' },
  { value: 'NEGOTIABLE', label: 'Negotiable' },
  { value: 'AUCTION', label: 'Auction' },
];

export function CreateSupplyListingPage() {
  const navigate = useNavigate();
  const createSupplyListing = useCreateSupplyListing();
  const [formData, setFormData] = useState<SupplyListingCreateInput>({
    facility_id: '',
    material_profile_id: '',
    material_concept_id: '',
    available_quantity: '',
    quantity_unit: 'TONNE',
    supply_frequency: 'ONE_OFF',
    physical_form: 'POWDER',
    availability_date: '',
    expected_recurring_availability: false,
    location: '',
    pricing_type: 'POA',
    currency: 'INR',
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [apiError, setApiError] = useState<string | null>(null);

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setErrors({});
    setApiError(null);
    const nextErrors: Record<string, string> = {};

    if (!formData.facility_id) {
      nextErrors.facility_id = 'Facility is required';
    }
    if (!formData.material_profile_id) {
      nextErrors.material_profile_id = 'Material profile is required';
    }
    if (!formData.material_concept_id) {
      nextErrors.material_concept_id = 'Material concept is required';
    }
    if (!formData.available_quantity || parseFloat(formData.available_quantity) <= 0) {
      nextErrors.available_quantity = 'Valid quantity is required';
    }
    if (!formData.availability_date) {
      nextErrors.availability_date = 'Availability date is required';
    }
    if (!formData.location) {
      nextErrors.location = 'Location is required';
    }

    if (Object.keys(nextErrors).length > 0) {
      setErrors(nextErrors);
      return;
    }

    createSupplyListing.mutate(formData, {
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
        title="Create Supply Listing"
        description={
          "Publish a supply listing for material your organisation can offer. All sensitive fields remain restricted to your organisation."
        }
      />

      <form onSubmit={handleSubmit} className="space-y-6">
        {apiError && <Alert variant="error">{apiError}</Alert>}
        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Material & Source
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Facility *
              </label>
              <Input
                placeholder="Facility ID"
                value={formData.facility_id}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, facility_id: e.target.value }))
                }
              />
              {errors.facility_id && (
                <p className="text-xs text-circuit-error">{errors.facility_id}</p>
              )}
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Material Profile *
              </label>
              <Input
                placeholder="Material Profile ID"
                value={formData.material_profile_id}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    material_profile_id: e.target.value,
                  }))
                }
              />
              {errors.material_profile_id && (
                <p className="text-xs text-circuit-error">
                  {errors.material_profile_id}
                </p>
              )}
            </div>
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
                <p className="text-xs text-circuit-error">
                  {errors.material_concept_id}
                </p>
              )}
            </div>
          </div>
        </Card>

        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Quantity & Commercial
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Available Quantity *
              </label>
              <Input
                type="number"
                placeholder="0"
                value={formData.available_quantity}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, available_quantity: e.target.value }))
                }
              />
              {errors.available_quantity && (
                <p className="text-xs text-circuit-error">{errors.available_quantity}</p>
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
                Min Order Qty
              </label>
              <Input
                type="number"
                placeholder="0"
                value={formData.minimum_order_quantity ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    minimum_order_quantity: e.target.value || null,
                  }))
                }
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Frequency
              </label>
              <Select
                value={formData.supply_frequency}
                onValueChange={(v) =>
                  setFormData((f) => ({
                    ...f,
                    supply_frequency: v as SupplyFrequency,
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
            Physical & Logistics
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Physical Form
              </label>
              <Select
                value={formData.physical_form}
                onValueChange={(v) =>
                  setFormData((f) => ({
                    ...f,
                    physical_form: v as PhysicalForm,
                  }))
                }
              >
                {FORM_OPTIONS.map((o) => (
                  <Select.Option key={o.value} value={o.value}>
                    {o.label}
                  </Select.Option>
                ))}
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Packaging
              </label>
              <Input
                placeholder="e.g. Bulk bags"
                value={formData.packaging ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, packaging: e.target.value || null }))
                }
              />
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Availability Date *
              </label>
              <Input
                type="date"
                value={formData.availability_date}
                onChange={(e) =>
                  setFormData((f) => ({ ...f, availability_date: e.target.value }))
                }
              />
              {errors.availability_date && (
                <p className="text-xs text-circuit-error">{errors.availability_date}</p>
              )}
            </div>
          </div>
        </Card>

        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Pricing & Location
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Pricing Type
              </label>
              <Select
                value={formData.pricing_type}
                onValueChange={(v) =>
                  setFormData((f) => ({ ...f, pricing_type: v as PricingType }))
                }
              >
                {PRICING_OPTIONS.map((o) => (
                  <Select.Option key={o.value} value={o.value}>
                    {o.label}
                  </Select.Option>
                ))}
              </Select>
            </div>
            <div className="flex flex-col gap-2">
              <label className="text-xs font-medium text-circuit-muted">
                Asking Price
              </label>
              <Input
                type="number"
                placeholder="0.00"
                value={formData.asking_price ?? ''}
                onChange={(e) =>
                  setFormData((f) => ({
                    ...f,
                    asking_price: e.target.value || null,
                  }))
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
                Location *
              </label>
              <Input
                placeholder="Generalised location (e.g. Nagpur, Maharashtra)"
                value={formData.location}
                onChange={(e) => setFormData((f) => ({ ...f, location: e.target.value }))}
              />
              {errors.location && (
                <p className="text-xs text-circuit-error">{errors.location}</p>
              )}
            </div>
          </div>
        </Card>

        <Card className="p-5 sm:p-6">
          <h3 className="text-base font-semibold text-circuit-text mb-4">
            Description
          </h3>
          <Textarea
            placeholder="Describe the material, quality, source, and any relevant details..."
            value={formData.listing_description ?? ''}
            onChange={(e) =>
              setFormData((f) => ({
                ...f,
                listing_description: e.target.value || null,
              }))
            }
          />
        </Card>

        <div className="flex items-center justify-between">
          <Button
            type="button"
            variant="outline"
            onClick={() => navigate('/exchange/listings')}
          >
            Cancel
          </Button>
          <Button
            type="submit"
            isLoading={createSupplyListing.isPending}
          >
            Create Listing
          </Button>
        </div>
      </form>
    </PageContainer>
  );
}
