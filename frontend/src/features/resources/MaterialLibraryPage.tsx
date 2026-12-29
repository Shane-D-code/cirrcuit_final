import { useQuery } from '@tanstack/react-query';
import { Microscope, Leaf } from 'lucide-react';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';

export function MaterialLibraryPage() {
  const profilesQuery = useQuery({
    queryKey: ['material-intelligence', 'profiles'],
    queryFn: async () => {
      const response = await materialIntelligenceService.listProfiles();
      return response.items ?? [];
    },
    staleTime: 15_000,
  });

  const profiles = profilesQuery.data ?? [];

  if (profilesQuery.isPending) {
    return <LoadingState label="Loading material profiles…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <Microscope className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Material profiles
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {profiles.length} canonical material identity{profiles.length !== 1 ? 'es' : ''}
            </p>
          </div>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              { key: 'profile_name', label: 'Material profile' },
              { key: 'profile_type', label: 'Type' },
              { key: 'profile_status', label: 'Status' },
              { key: 'observation_count', label: 'Observations' },
            ]}
            data={profiles}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={Leaf}
            emptyTitle="No material profiles"
            emptyDescription="Material profiles are created from extracted documents or registered directly."
          />
        </div>
      </Card>

      {profiles.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Leaf}
            title="No material profiles yet"
            description="Upload and extract a document, or register a material profile, to begin building material intelligence."
          />
        </Card>
      )}
    </div>
  );
}
