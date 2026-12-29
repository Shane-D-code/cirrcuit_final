import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { FilterBar } from '@/components/workspace/FilterBar';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Layers } from 'lucide-react';
import { usePublicDemandListings } from '@/hooks/useListings';
import type { ListingStatus, QuantityUnit } from '@/types/listing';
import { LISTING_STATUS_LABELS, LISTING_STATUS_TONES } from '@/types/listing';

const STATUS_OPTIONS: { value: ListingStatus; label: string }[] = [
  { value: 'PUBLISHED', label: 'Published' },
  { value: 'DRAFT', label: 'Draft' },
  { value: 'PENDING_REVIEW', label: 'Pending Review' },
  { value: 'PAUSED', label: 'Paused' },
  { value: 'CLOSED', label: 'Closed' },
];

const UNIT_OPTIONS: { value: QuantityUnit; label: string }[] = [
  { value: 'TONNE', label: 'Tonnes' },
  { value: 'KG', label: 'Kilograms' },
  { value: 'CUBIC_METER', label: 'Cubic Meters' },
  { value: 'LITRE', label: 'Litres' },
  { value: 'BAG', label: 'Bags' },
  { value: 'OTHER', label: 'Other' },
];

export function DemandExplorerPage() {
  const navigate = useNavigate();
  const [filters, setFilters] = useState<{
    material?: string;
    location?: string;
    status?: ListingStatus;
    min_quantity?: string;
    max_quantity?: string;
    quantity_unit?: QuantityUnit;
    page: number;
    page_size: number;
  }>({
    page: 1,
    page_size: 20,
  });

  const {
    data,
    isPending,
    error,
  } = usePublicDemandListings({
    material_concept_id: filters.material || undefined,
    location: filters.location || undefined,
    status: filters.status || undefined,
    min_quantity: filters.min_quantity || undefined,
    max_quantity: filters.max_quantity || undefined,
    quantity_unit: filters.quantity_unit || undefined,
    page: filters.page,
    page_size: filters.page_size,
  });

  const listings = data?.items ?? [];
  const total = data?.total ?? 0;
  const pages = data?.pages ?? 0;

  if (isPending) {
    return (
      <PageContainer>
        <PageHeader
          breadcrumb={<Breadcrumbs />}
          eyebrow="Exchange"
          title="Demand Listings"
          description="Browse published demand listings from organisations seeking industrial materials."
        />
        <LoadingState label="Loading listings…" className="py-16" />
      </PageContainer>
    );
  }

  if (error) {
    return (
      <PageContainer>
        <PageHeader
          breadcrumb={<Breadcrumbs />}
          eyebrow="Exchange"
          title="Demand Listings"
          description="Browse published demand listings from organisations seeking industrial materials."
        />
        <Card className="p-8 text-center">
          <p className="text-sm text-circuit-error">Error loading listings: {error.message}</p>
        </Card>
      </PageContainer>
    );
  }

  const statusFilterOptions = STATUS_OPTIONS.map((o) => ({
    label: o.label,
    value: o.value,
  }));

  const unitFilterOptions = UNIT_OPTIONS.map((o) => ({
    label: o.label,
    value: o.value,
  }));

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Demand Listings"
        description={
          "Browse published demand listings from organisations seeking industrial materials. Use filters to narrow results by material, location, quantity, and status."
        }
        actions={
          <Button
            onClick={() => navigate('/exchange/demand/create')}
          >
            Create demand
          </Button>
        }
      />

      <FilterBar
        selects={[
          {
            id: 'material',
            label: 'Material concept',
            value: filters.material ?? '',
            onChange: (value) =>
              setFilters((f) => ({ ...f, material: value, page: 1 })),
            options: [],
            placeholder: 'Material concept',
          },
          {
            id: 'location',
            label: 'Location',
            value: filters.location ?? '',
            onChange: (value) =>
              setFilters((f) => ({ ...f, location: value, page: 1 })),
            options: [],
            placeholder: 'Location',
          },
          {
            id: 'status',
            label: 'Status',
            value: filters.status ?? '',
            onChange: (value) =>
              setFilters((f) => ({ ...f, status: value as ListingStatus, page: 1 })),
            options: statusFilterOptions,
            placeholder: 'All statuses',
          },
          {
            id: 'quantity_unit',
            label: 'Unit',
            value: filters.quantity_unit ?? '',
            onChange: (value) =>
              setFilters((f) => ({ ...f, quantity_unit: value as QuantityUnit, page: 1 })),
            options: unitFilterOptions,
            placeholder: 'All units',
          },
        ]}
      />

      <Card className="p-6">
        <div className="flex items-start justify-between gap-3 mb-4">
          <div>
            <h3 className="font-display text-lg font-medium text-circuit-text">
              Demand Listings
            </h3>
            <p className="mt-1 text-xs text-circuit-secondary">
              {total} listing{total !== 1 ? 's' : ''} found
            </p>
          </div>
        </div>

        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'material_concept_id',
                label: 'Material',
                render: (_v, row) => (
                  <div className="min-w-0">
                    <p className="text-circuit-text font-medium text-sm font-mono">
                      {row.material_concept_id}
                    </p>
                    <p className="text-xs text-circuit-secondary">
                      {row.listing_description ?? 'No description'}
                    </p>
                  </div>
                ),
              },
              {
                key: 'required_quantity',
                label: 'Required Qty',
                render: (_v, row) => (
                  <p className="text-circuit-text font-mono text-sm">
                    {row.required_quantity} {row.quantity_unit}
                  </p>
                ),
              },
              {
                key: 'delivery_location',
                label: 'Delivery Location',
                render: (_v, row) => (
                  <p className="text-circuit-secondary text-sm">{row.delivery_location}</p>
                ),
              },
              {
                key: 'status',
                label: 'Status',
                render: (_v, row) => (
                  <Badge
                    variant={
                      LISTING_STATUS_TONES[row.status as ListingStatus] ??
                      'neutral'
                    }
                  >
                    {LISTING_STATUS_LABELS[row.status as ListingStatus]}
                  </Badge>
                ),
              },
              {
                key: 'target_delivery_date',
                label: 'Target Delivery',
                render: (_v, row) => (
                  <p className="text-circuit-secondary text-sm">
                    {row.target_delivery_date}
                  </p>
                ),
              },
              {
                key: 'actions',
                label: 'Actions',
                render: (_v, row) => (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => navigate(`/exchange/demand/${row.id}`)}
                  >
                    View
                  </Button>
                ),
              },
            ]}
            data={listings}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={Layers}
            emptyTitle="No listings found"
            emptyDescription="No listings found matching your filters. Adjust your filters or create a new listing."
          />
        </div>

        {pages > 1 && (
          <div className="mt-6 flex items-center justify-between">
            <div className="text-xs text-circuit-secondary">
              Page {filters.page} of {pages}
            </div>
            <div className="flex gap-1">
              <Button
                variant="outline"
                size="sm"
                disabled={filters.page <= 1}
                onClick={() =>
                  setFilters((f) => ({ ...f, page: f.page - 1 }))
                }
              >
                Previous
              </Button>
              <Button
                variant="outline"
                size="sm"
                disabled={filters.page >= pages}
                onClick={() =>
                  setFilters((f) => ({ ...f, page: f.page + 1 }))
                }
              >
                Next
              </Button>
            </div>
          </div>
        )}
      </Card>
    </PageContainer>
  );
}
