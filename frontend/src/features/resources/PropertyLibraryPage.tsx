import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Microscope, ClipboardList } from 'lucide-react';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { PropertyCard } from '@/components/workspace/PropertyCard';

export function PropertyLibraryPage() {
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [selectedProfile, setSelectedProfile] = useState<any>(null);

  const profilesQuery = useQuery({
    queryKey: ['material-intelligence', 'profiles'],
    queryFn: async () => {
      const response = await materialIntelligenceService.listProfiles();
      return response.items ?? [];
    },
    staleTime: 15_000,
  });

  const profiles = profilesQuery.data ?? [];

  const observationsQuery = useQuery({
    queryKey: ['material-intelligence', 'observations', selectedProfileId],
    queryFn: async () => {
      const response = await materialIntelligenceService.listObservations(selectedProfileId!);
      return response;
    },
    enabled: !!selectedProfileId,
    staleTime: 15_000,
  });

  const observations =
    observationsQuery.data ?? (Array.isArray(observationsQuery.data) ? observationsQuery.data : []);

  if (profilesQuery.isPending) {
    return <LoadingState label="Loading properties…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
          <div>
            <div className="flex items-center gap-2">
              <ClipboardList className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Material properties
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              Measured values, units, test methods and evidence for characterised materials.
            </p>
          </div>
        </div>
        <div className="overflow-auto">
          <DataTable
            columns={[
              { key: 'profile_name', label: 'Material profile' },
              { key: 'profile_type', label: 'Type' },
              { key: 'observation_count', label: 'Properties' },
            ]}
            data={profiles}
            getRowKey={(row) => (row as { id: string }).id}
            emptyIcon={ClipboardList}
            emptyTitle="No properties recorded"
            emptyDescription="Properties are extracted from documents or added as observations on material profiles."
          />
        </div>
      </Card>

      {selectedProfile && (
        <DetailDrawer
          open={true}
          onClose={() => {
            setSelectedProfile(null);
            setSelectedProfileId(null);
          }}
          title={`${selectedProfile.profile_name} — properties`}
          icon={Microscope}
        >
          <div className="space-y-4">
            <p className="text-sm text-circuit-secondary">
              {selectedProfile.observation_count ?? 0} property observation{selectedProfile.observation_count !== 1 ? 's' : ''}
            </p>
            {observationsQuery.isPending ? (
              <LoadingState label="Loading properties…" className="py-4" />
            ) : observationsQuery.isError ? (
              <p className="text-sm text-[#8a2a2a]">
                Unable to load properties: {observationsQuery.error?.message}
              </p>
            ) : observations.length === 0 ? (
              <EmptyState compact title="No properties" description="This material profile has no recorded observations yet." />
            ) : (
              <div className="space-y-3">
                {observations.map((obs) => (
                  <PropertyCard
                    key={obs.id}
                    name={obs.property_name}
                    value={obs.numeric_value ?? obs.raw_value}
                    unit={obs.canonical_unit ?? obs.raw_unit}
                    basis={obs.measurement_basis}
                    method={obs.measurement_method ?? obs.test_standard}
                    sample={obs.sample_identifier}
                    validationStatus={obs.validation_outcome ?? undefined}
                    evidenceReference={obs.evidence_record_id ?? undefined}
                  />
                ))}
              </div>
            )}
          </div>
        </DetailDrawer>
      )}

      {profiles.length === 0 && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={ClipboardList}
            title="No properties recorded"
            description="Characterise materials to record measured properties with full source traceability."
          />
        </Card>
      )}
    </div>
  );
}
