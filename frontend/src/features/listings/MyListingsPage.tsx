import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useMySupplyListings } from '@/hooks/useListings';
import { useMyDemandListings } from '@/hooks/useListings';
import { useAuthStore } from '@/stores/authStore';
import type {
  SupplyListingRestricted,
  DemandListingRestricted,
  ListingStatus,
} from '@/types/listing';
import { LISTING_STATUS_LABELS, LISTING_STATUS_TONES } from '@/types/listing';

export function MyListingsPage() {
  const user = useAuthStore((state) => state.user);

  const { data: supplyListings, isPending: supplyPending } =
    useMySupplyListings();
  const { data: demandListings, isPending: demandPending } =
    useMyDemandListings();

  const isPending = supplyPending || demandPending;
  const orgId = user?.organisation_id ?? '';

  if (isPending) {
    return (
      <PageContainer>
        <div className="flex items-center justify-center h-64">
          Loading your listings…
        </div>
      </PageContainer>
    );
  }

  const supply = (supplyListings ?? []) as SupplyListingRestricted[];
  const demand = (demandListings ?? []) as DemandListingRestricted[];

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="My Listings"
        description={
          'Manage your organisation’s supply and demand listings. Restricted fields are visible only to your organisation.'
        }
      />

      <Card className="p-5 sm:p-6 mb-4">
        <div className="flex items-start justify-between gap-3 mb-4">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Your Listings ({orgId})
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              {supply.length} supply • {demand.length} demand
            </p>
          </div>
          <div className="flex gap-2">
            <Button
              onClick={() => {
                // Navigate handled by router
              }}
            >
              Create Supply
            </Button>
            <Button
              onClick={() => {
                // Navigate handled by router
              }}
            >
              Create Demand
            </Button>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          {/* Supply Listings */}
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-circuit-text uppercase tracking-wider">
              Supply Listings
            </h3>
            <div className="space-y-3">
              {supply.length === 0 ? (
                <div className="py-4 text-center text-circuit-secondary text-sm">
                  No supply listings.
                </div>
              ) : (
                supply.map((listing) => (
                  <Card key={listing.id} className="p-4 border border-circuit-border/70">
                    <div className="flex items-start justify-between mb-2">
                      <p className="text-sm font-medium text-circuit-text">
                        {listing.material_concept_id}
                      </p>
                      <Badge
                        variant={
                          LISTING_STATUS_TONES[
                            listing.status as ListingStatus
                          ] ?? 'neutral'
                        }
                      >
                        {LISTING_STATUS_LABELS[
                          listing.status as ListingStatus
                        ]}
                      </Badge>
                    </div>
                    <p className="text-xs text-circuit-muted mb-2">
                      {listing.available_quantity} {listing.quantity_unit} •
                      {listing.location}
                    </p>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          // View details
                        }}
                      >
                        View
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          // Edit
                        }}
                      >
                        Edit
                      </Button>
                    </div>
                  </Card>
                ))
              )}
            </div>
          </div>

          {/* Demand Listings */}
          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-circuit-text uppercase tracking-wider">
              Demand Listings
            </h3>
            <div className="space-y-3">
              {demand.length === 0 ? (
                <div className="py-4 text-center text-circuit-secondary text-sm">
                  No demand listings.
                </div>
              ) : (
                demand.map((listing) => (
                  <Card key={listing.id} className="p-4 border border-circuit-border/70">
                    <div className="flex items-start justify-between mb-2">
                      <p className="text-sm font-medium text-circuit-text">
                        {listing.material_concept_id}
                      </p>
                      <Badge
                        variant={
                          LISTING_STATUS_TONES[
                            listing.status as ListingStatus
                          ] ?? 'neutral'
                        }
                      >
                        {LISTING_STATUS_LABELS[
                          listing.status as ListingStatus
                        ]}
                      </Badge>
                    </div>
                    <p className="text-xs text-circuit-muted mb-2">
                      {listing.required_quantity} {listing.quantity_unit} •
                      {listing.delivery_location}
                    </p>
                    <div className="flex gap-2">
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          // View details
                        }}
                      >
                        View
                      </Button>
                      <Button
                        size="sm"
                        variant="outline"
                        onClick={() => {
                          // Edit
                        }}
                      >
                        Edit
                      </Button>
                    </div>
                  </Card>
                ))
              )}
            </div>
          </div>
        </div>
      </Card>
    </PageContainer>
  );
}
