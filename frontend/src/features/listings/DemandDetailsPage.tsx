import { useParams } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { usePublicDemandListing } from '@/hooks/useListings';
import { useMyDemandListing } from '@/hooks/useListings';
import { useAuthStore } from '@/stores/authStore';
import {
  DemandListingPublic,
  DemandListingRestricted,
  ListingStatus,
  LISTING_STATUS_LABELS,
  LISTING_STATUS_TONES,
} from '@/types/listing';

export function DemandDetailsPage() {
  const { listingId } = useParams();

  const publicQuery = usePublicDemandListing(listingId ?? '');
  const myQuery = useMyDemandListing(listingId ?? '');

  const data = publicQuery.data ?? myQuery.data;
  const isPending = publicQuery.isPending || myQuery.isPending;
  const user = useAuthStore((state) => state.user);
  const isOwner =
    user && data && 'organisation_id' in data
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

  const listing = data as DemandListingPublic & Partial<DemandListingRestricted>;

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Demand Listing Details"
        description={
          'View the details of this demand listing. Sensitive fields are restricted to the buying organisation.'
        }
      />

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <div className="lg:col-span-2 space-y-6">
          <Card className="p-5 sm:p-6">
            <div className="flex items-start justify-between mb-4">
              <div>
                <h3 className="text-lg font-semibold text-circuit-text">
                  Demand Listing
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
              {listing.intended_application_id && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Intended Application
                  </p>
                  <p className="text-circuit-text">
                    {listing.intended_application_id}
                  </p>
                </div>
              )}
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Required Quantity
                </p>
                <p className="text-circuit-text font-mono">
                  {listing.required_quantity} {listing.quantity_unit}
                </p>
              </div>
              {listing.minimum_quantity && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Minimum Quantity
                  </p>
                  <p className="text-circuit-text font-mono">
                    {listing.minimum_quantity} {listing.quantity_unit}
                  </p>
                </div>
              )}
              {listing.maximum_quantity && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Maximum Quantity
                  </p>
                  <p className="text-circuit-text font-mono">
                    {listing.maximum_quantity} {listing.quantity_unit}
                  </p>
                </div>
              )}
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Delivery Location
                </p>
                <p className="text-circuit-text">{listing.delivery_location}</p>
              </div>
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Target Delivery Date
                </p>
                <p className="text-circuit-text">
                  {listing.target_delivery_date}
                </p>
              </div>
              <div>
                <p className="text-xs font-medium text-circuit-muted">
                  Delivery Frequency
                </p>
                <p className="text-circuit-text">{listing.delivery_frequency}</p>
              </div>
              {listing.target_price && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Target Price
                  </p>
                  <p className="text-circuit-text font-mono">
                    {listing.target_price} {listing.currency}
                  </p>
                </div>
              )}
              {listing.required_material_properties && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Required Material Properties
                  </p>
                  <ul className="text-sm text-circuit-text space-y-1">
                    {Array.isArray(listing.required_material_properties) &&
                      listing.required_material_properties.map((prop, idx) => (
                        <li key={idx} className="flex gap-2">
                          <span className="font-mono">
                            {(prop as { property_code: string }).property_code}
                          </span>
                          {(prop as { min_value: string | null }).min_value && (
                            <span>
                              {(prop as { min_value: string | null }).min_value}
                            </span>
                          )}
                          {(prop as { max_value: string | null }).max_value && (
                            <span>
                              to {(prop as { max_value: string | null }).max_value}
                            </span>
                          )}
                          {(prop as { unit: string | null }).unit && (
                            <span>
                              {(prop as { unit: string | null }).unit}
                            </span>
                          )}
                          {(prop as { is_mandatory: boolean }).is_mandatory && (
                            <span className="text-circuit-error text-xs">
                              (mandatory)
                            </span>
                          )}
                        </li>
                      ))}
                  </ul>
                </div>
              )}
              {listing.listing_description && (
                <div>
                  <p className="text-xs font-medium text-circuit-muted">
                    Description
                  </p>
                  <p className="text-circuit-text">{listing.listing_description}</p>
                </div>
              )}
            </div>
          </Card>
        </div>

        <div className="lg:col-span-1 space-y-6">
          {!isOwner ? (
            <Card className="p-5 sm:p-6 space-y-4">
              <h3 className="text-base font-semibold text-circuit-text">
                Public Information
              </h3>
              <p className="text-xs text-circuit-muted">
                This listing is published. Some details are restricted to the
                buying organisation.
              </p>
              <Button>
                Express Interest
              </Button>
            </Card>
          ) : null}
        </div>
      </div>
    </PageContainer>
  );
}
