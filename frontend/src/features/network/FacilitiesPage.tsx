import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Factory, Building2, Plus } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Alert } from '@/components/ui/Alert';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { Link } from 'react-router-dom';
import { getApiError } from '@/utils/apiError';

export function FacilitiesPage() {
  const queryClient = useQueryClient();
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [name, setName] = useState('');
  const [facilityType, setFacilityType] = useState('STEEL_PLANT');
  const [industrialSector, setIndustrialSector] = useState('Steel & Metallurgy');
  const [city, setCity] = useState('');
  const [stateName, setStateName] = useState('');
  const [country, setCountry] = useState('India');
  const [description, setDescription] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  const facilitiesQuery = useQuery({
    queryKey: ['network', 'facilities'],
    queryFn: async () => knowledgeGraphService.listFacilities(),
    staleTime: 15_000,
  });

  const createMutation = useMutation({
    mutationFn: knowledgeGraphService.createFacility,
    onSuccess: () => {
      setFormError(null);
      setName('');
      setCity('');
      setStateName('');
      setDescription('');
      setShowCreateForm(false);
      queryClient.invalidateQueries({ queryKey: ['network'] });
      queryClient.invalidateQueries({ queryKey: ['knowledge-graph'] });
    },
    onError: (err) => {
      setFormError(getApiError(err).message);
    },
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!name.trim()) {
      setFormError('Facility name is required.');
      return;
    }
    createMutation.mutate({
      name: name.trim(),
      facility_type: facilityType.trim() || undefined,
      industrial_sector: industrialSector.trim() || undefined,
      city: city.trim() || undefined,
      state: stateName.trim() || undefined,
      country: country.trim() || undefined,
      description: description.trim() || undefined,
    });
  };

  const facilities = facilitiesQuery.data ?? [];

  if (facilitiesQuery.isPending) {
    return <LoadingState label="Loading facilities…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between gap-4">
          <div>
            <div className="flex items-center gap-2">
              <Building2 className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                Registered facilities
              </h3>
            </div>
            <p className="mt-0.5 text-sm text-circuit-text">
              {facilities.length} facility{facilities.length !== 1 ? 'ies' : ''} registered in your organisation.
            </p>
          </div>
          <Button size="sm" onClick={() => setShowCreateForm((v) => !v)}>
            <Plus className="h-3.5 w-3.5 mr-1" />
            Register facility
          </Button>
        </div>

        {showCreateForm && (
          <div className="border-b border-circuit-border/70 p-5 bg-circuit-surface/40">
            <form onSubmit={handleCreate} className="space-y-3">
              <h4 className="text-xs font-semibold uppercase tracking-wider text-circuit-text">
                New industrial facility
              </h4>
              {formError && <Alert variant="error" title="Unable to register facility">{formError}</Alert>}
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  id="facility-name"
                  label="Facility name *"
                  placeholder="e.g. Hazira Steel Works"
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                />
                <Input
                  id="facility-type"
                  label="Facility type"
                  placeholder="e.g. STEEL_PLANT"
                  value={facilityType}
                  onChange={(e) => setFacilityType(e.target.value)}
                />
                <Input
                  id="facility-sector"
                  label="Industrial sector"
                  value={industrialSector}
                  onChange={(e) => setIndustrialSector(e.target.value)}
                />
                <Input
                  id="facility-city"
                  label="City"
                  value={city}
                  onChange={(e) => setCity(e.target.value)}
                />
                <Input
                  id="facility-state"
                  label="State / region"
                  value={stateName}
                  onChange={(e) => setStateName(e.target.value)}
                />
                <Input
                  id="facility-country"
                  label="Country"
                  value={country}
                  onChange={(e) => setCountry(e.target.value)}
                />
              </div>
              <Input
                id="facility-description"
                label="Description"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
              <div className="flex items-center gap-2">
                <Button type="submit" size="sm" isLoading={createMutation.isPending}>
                  Save facility
                </Button>
                <Button type="button" size="sm" variant="ghost" onClick={() => setShowCreateForm(false)}>
                  Cancel
                </Button>
              </div>
            </form>
          </div>
        )}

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

      {facilities.length === 0 && !showCreateForm && (
        <Card className="p-6 text-center">
          <EmptyState
            compact
            icon={Factory}
            title="No facilities registered"
            description="Add an industrial facility to begin building your industrial network."
            action={
              <Button size="sm" onClick={() => setShowCreateForm(true)}>
                Register facility
              </Button>
            }
          />
        </Card>
      )}
    </div>
  );
}
