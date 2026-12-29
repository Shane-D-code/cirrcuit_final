import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Textarea } from '@/components/ui/Textarea';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useMySupplyListing, useUpdateSupplyListing } from '@/hooks/useListings';


export function EditSupplyListingPage() {
  const { listingId } = useParams();
  const navigate = useNavigate();
  const { data: listing, isPending } = useMySupplyListing(listingId ?? '');
  const updateSupplyListing = useUpdateSupplyListing();

  if (!listingId) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">
          Listing not specified.
        </div>
      </PageContainer>
    );
  }

  if (isPending) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">
          Loading listing…
        </div>
      </PageContainer>
    );
  }

  if (!listing) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64 text-circuit-secondary">
          Listing not found or not accessible.
        </div>
      </PageContainer>
    );
  }

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    const formData = new FormData(e.currentTarget as HTMLFormElement);
    const input: Record<string, unknown> = {};
    for (const [key, value] of formData.entries()) {
      if (value) input[key] = value;
    }
    updateSupplyListing.mutate(
      { listingId, input },
      {
        onSuccess: () => {
          navigate(`/exchange/listings/${listingId}`);
        },
      }
    );
  };

  return (
    <PageContainer className="max-w-2xl space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Edit Supply Listing"
        description={
          'Update listing details. Only DRAFT or REJECTED listings can be edited.'
        }
      />

      <Card className="p-5 sm:p-6">
        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Available Quantity
            </label>
            <Input
              type="number"
              defaultValue={listing.available_quantity}
              name="available_quantity"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Minimum Order Quantity
            </label>
            <Input
              type="number"
              defaultValue={listing.minimum_order_quantity ?? ''}
              name="minimum_order_quantity"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Location
            </label>
            <Input
              defaultValue={listing.location}
              name="location"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Pricing Type
            </label>
            <Select
              defaultValue={listing.pricing_type}
              name="pricing_type"
            >
              <option value="POA">Price on Application</option>
              <option value="FIXED">Fixed Price</option>
              <option value="NEGOTIABLE">Negotiable</option>
              <option value="AUCTION">Auction</option>
            </Select>
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Asking Price
            </label>
            <Input
              type="number"
              defaultValue={listing.asking_price ?? ''}
              name="asking_price"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Description
            </label>
            <Textarea
              defaultValue={listing.listing_description ?? ''}
              name="listing_description"
            />
          </div>
          <div className="flex flex-col gap-2">
            <label className="text-xs font-medium text-circuit-muted">
              Expiry Date
            </label>
            <Input
              type="date"
              defaultValue={listing.expiry_date ?? ''}
              name="expiry_date"
            />
          </div>

          <div className="flex items-center justify-between pt-4">
            <Button
              type="button"
              variant="outline"
              onClick={() => navigate(`/exchange/listings/${listingId}`)}
            >
              Cancel
            </Button>
            <Button type="submit" isLoading={updateSupplyListing.isPending}>
              Save Changes
            </Button>
          </div>
        </form>
      </Card>
    </PageContainer>
  );
}
