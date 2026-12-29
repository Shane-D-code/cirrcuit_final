import { useParams, useNavigate } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { usePublicSupplyListing } from '@/hooks/useListings';
import { useMySupplyListing } from '@/hooks/useListings';
import { useAuthStore } from '@/stores/authStore';
import {
  SupplyListingPublic,
  SupplyListingRestricted,
  ListingStatus,
  LISTING_STATUS_LABELS,
  LISTING_STATUS_TONES,
} from '@/types/listing';

export function SupplyListingDetailsPage() {
  const { listingId } = useParams();
  const navigate = useNavigate();
  const user = useAuthStore((state) => state.user);

  const publicQuery = usePublicSupplyListing(listingId ?? '');
  const myQuery = useMySupplyListing(listingId ?? '');

  const data = publicQuery.data ?? myQuery.data;
  const isPending = publicQuery.isPending || myQuery.isPending;
  const isOwner = user && data && 'organisation_id' in data
    ? data.organisation_id === user.organisation_id
    : false;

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

  if (!data) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64 text-circuit-secondary">
          Listing not found or not accessible.
        </div>
      </PageContainer>
    );
  }

  const listing = data as SupplyListingPublic & Partial<SupplyListingRestricted>;

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Supply Listing Details"
        description={
          'View the details of this supply listing. Sensitive fields are restricted to the owning organisation.'
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Main details */}
        <div className="lg:col-span-2 space-y-6">
          <Card className="p-5 sm:p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-lg font-semibold text-circuit-text">
                  Supply Listing
                </h3>
                <p className="mt-1 text-xs text-circuit-muted text-mono">
                  {listing.id}
                </p>
              </div>
              <Badge
                variant={
                  LISTING_STATUS_TONES[
                    listing.status as ListingStatus
                  ] ?? 'neutral'
                }
              >
                {LISTING_STATUS_LABELS[listing.status as ListingStatus]}
              </Badge>
            </div>

            <div className="space-y-4">
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Material Concept
                </p>
                <p className="text-circuit-text">{listing.material_concept_id}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Available Quantity
                </p>
                <p className="text-circuit-text font-mono">
                  {listing.available_quantity} {listing.quantity_unit}
                </p>
              </div>
              {listing.minimum_order_quantity && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Minimum Order Quantity
                  </p>
                  <p className="text-circuit-text font-mono">
                    {listing.minimum_order_quantity} {listing.quantity_unit}
                  </p>
                </div>
              )}
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Supply Frequency
                </p>
                <p className="text-circuit-text">{listing.supply_frequency}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Physical Form
                </p>
                <p className="text-circuit-text">{listing.physical_form}</p>
              </div>
              {listing.packaging && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Packaging
                  </p>
                  <p className="text-circuit-text">{listing.packaging}</p>
                </div>
              )}
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Availability Date
                </p>
                <p className="text-circuit-text">{listing.availability_date}</p>
              </div>
              {listing.expiry_date && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Expiry Date
                  </p>
                  <p className="text-circuit-text">{listing.expiry_date}</p>
                </div>
              )}
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Location
                </p>
                <p className="text-circuit-text">{listing.location}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Pricing Type
                </p>
                <p className="text-circuit-text">{listing.pricing_type}</p>
              </div>
              {listing.asking_price && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Asking Price
                  </p>
                  <p className="text-circuit-text font-mono">
                    {listing.asking_price} {listing.currency}
                  </p>
                </div>
              )}
              {listing.listing_description && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Description
                  </p>
                  <p className="text-circuit-text">
                    {listing.listing_description}
                  </p>
                </div>
              )}
            </div>
          </Card>
        </div>

        {/* Actions / Owner-only info */}
        <div className="lg:col-span-1 space-y-6">
          {isOwner ? (
            <Card className="p-5 sm:p-6 space-y-4">
              <h3 className="text-base font-semibold text-circuit-text">
                Organisation Actions
              </h3>
              <Button
                onClick={() => navigate(`/exchange/listings/${listingId}/edit`)}
                disabled={listing.status === 'CLOSED' || listing.status === 'EXPIRED'}
              >
                Edit Listing
              </Button>
              {listing.status === 'DRAFT' && (
                <Button
                  onClick={() => {
                    if (
                      window.confirm(
                        'Submit this listing for review? Once submitted, it will be reviewed before publication.'
                      )
                    ) {
                      // Will call submit mutation
                    }
                  }}
                >
                  Submit for Review
                </Button>
              )}
              {listing.status === 'PENDING_REVIEW' && (
                <Button variant="outline">
                  Awaiting Review
                </Button>
              )}
              {listing.status === 'PUBLISHED' && (
                <>
                  <Button onClick={() => {}}>Pause Listing</Button>
                  <Button variant="outline" onClick={() => {}}>
                    Close Listing
                  </Button>
                </>
              )}
              {listing.status === 'PAUSED' && (
                <Button>Resume Listing</Button>
              )}
              {listing.status === 'REJECTED' && (
                <Button>Resubmit</Button>
              )}
              <p className="text-xs text-circuit-muted mt-2">
                Restricted fields (facility address, evidence, contacts) are only visible to your organisation.
              </p>
            </Card>
          ) : (
            <Card className="p-5 sm:p-6 space-y-4">
              <h3 className="text-base font-semibold text-circuit-text">
                Public Information
              </h3>
              <p className="text-xs text-circuit-muted">
                This listing is published and visible to verified organisations.
                Some details are restricted to the listing owner.
              </p>
              <Button
                onClick={() => {
                  // Contact/request action - would open a request form
                }}
              >
                Express Interest
              </Button>
            </Card>
          )}
        </div>
      </div>
    </PageContainer>
  );
}
