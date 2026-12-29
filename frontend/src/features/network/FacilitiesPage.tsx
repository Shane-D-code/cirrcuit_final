import { useQuery } from '@tanstack/react-query';
import { Factory, MapPin, Building2 } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Link } from 'react-router-dom';

export function FacilitiesPage() {
  const facilitiesQuery = useQuery({
    queryKey: ['network', 'facilities'],
    queryFn: async () => knowledgeGraphService.listFacilities(),
    staleTime: 15_000,
  });

  const facilities = facilitiesQuery.data ?? [];

  if (facilitiesQuery.isPending) {
    return <LoadingState label="Loading facilities…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Building2 className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Registered facilities
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {facilities.length} facility{facilities.length !== 1 ? 'ies' : ''}
              registered in your organisation.
            </p>
          </div>
          <MapPin className="h-5 w-5 text-circuit-secondary" aria-hidden="true" />
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              {
                key: 'name',
                label: 'Facility',
                render: (_v, row) => (
                  <Link
                    to={`/network/facilities/${row.id}`}
                    className="text-sm font-medium text-circuit-text hover:text-circuit-primary"
                  >
                    {row.name}
                  </Link>
                ),
              },
              { key: 'facility_type', label: 'Type' },
              { key: 'industrial_sector', label: 'Sector' },
              { key: 'city', label: 'Location' },
              {
                key: 'verification_status',
                label: 'Verification',
                render: (_v, row) => (
                  <Badge
                    variant={
                      row.verification_status === 'verified'
                        ? 'green'
                        : row.verification_status === 'under_review'
                        ? 'indigo'
                        : 'neutral'
                    }
                    className="text-[10px]"
                  >
                    {row.verification_status
                      ?.replace(/_/g, ' ')
                      .replace(/\b\w/g, (c: string) => c.toUpperCase())}
                  </Badge>
                ),
              },
            ]}
            data={facilities}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={Factory}
            emptyTitle="No facilities registered"
            emptyDescription="Register an industrial facility to begin mapping your network."
          />
        </div>
      </Card>

      {facilities.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Factory}
            title="No facilities registered"
            description="Add an industrial facility to begin building your industrial network."
          />
        </Card>
      )}
    </div>
  );
}
