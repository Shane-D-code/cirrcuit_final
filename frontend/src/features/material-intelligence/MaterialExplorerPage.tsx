import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Layers,
  Microscope,
  Plus,
  ChevronRight,
  Edit,
  X,
  ArrowRight,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import {
  materialIntelligenceService,
  type ListProfilesParams,
} from './api.service';
import type {
  MaterialProfileCreateInput,
  MaterialProfileRead,
  MaterialProfileSummary,
} from '@/types/material-intelligence';

function ProfileStatusBadge({ status }: { status: string }) {
  const toneMap: Record<string, 'success' | 'cyan' | 'neutral' | 'error'> = {
    ACTIVE: 'success',
    GLOBAL_REFERENCE: 'cyan',
    ARCHIVED: 'neutral',
    SUPERSEDED: 'error',
  };
  return (
    <Badge variant={toneMap[status] ?? 'neutral'}>
      {status.replace(/_/g, ' ')}
    </Badge>
  );
}

export function MaterialExplorerPage() {
  const queryClient = useQueryClient();
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  const [search, setSearch] = useState('');
  const [profileType, setProfileType] = useState<string | null>(null);
  const [materialConceptId, setMaterialConceptId] = useState<string | null>(null);
  const [selectedProfile, setSelectedProfile] = useState<MaterialProfileRead | null>(null);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [createError, setCreateError] = useState<string | null>(null);
  const [createForm, setCreateForm] = useState<{
    material_concept_id: string;
    profile_type: 'GLOBAL_REFERENCE' | 'ORGANISATION' | 'FACILITY' | 'BATCH' | 'HISTORICAL';
    profile_name: string;
    description: string | null;
    geographic_scope: string | null;
    industrial_sector: string | null;
    facility_reference: string | null;
    source_classification: string | null;
  }>({
    material_concept_id: '',
    profile_type: 'ORGANISATION',
    profile_name: '',
    description: '',
    geographic_scope: '',
    industrial_sector: '',
    facility_reference: '',
    source_classification: '',
  });

  const conceptsQuery = useQuery({
    queryKey: ['material-explorer', 'concepts', search],
    queryFn: async () => materialIntelligenceService.listMaterialConcepts(search || undefined),
    enabled: true,
  });

  const profilesParams: ListProfilesParams = {
    profile_type: profileType || undefined,
    organisation_id: undefined,
    material_concept_id: materialConceptId || undefined,
    page: 1,
    page_size: 50,
  };

  const profilesQuery = useQuery({
    queryKey: ['material-explorer', 'profiles', profilesParams],
    queryFn: async () => materialIntelligenceService.listProfiles(profilesParams),
    enabled: true,
  });

  const concepts = conceptsQuery.data ?? [];
  const profilesResponse = profilesQuery.data;
  const profiles = profilesResponse?.items ?? [];
  const total = profilesResponse?.total ?? 0;

  const createProfile = useMutation({
    mutationFn: (payload: {
      material_concept_id: string;
      profile_type: string;
      profile_name: string;
      description?: string | null;
      geographic_scope?: string | null;
      industrial_sector?: string | null;
      facility_reference?: string | null;
      source_classification?: string | null;
    }) => materialIntelligenceService.createProfile(payload as MaterialProfileCreateInput),
    onSuccess: (created) => {
      setCreateError(null);
      setCreateForm({
        material_concept_id: '',
        profile_type: 'ORGANISATION',
        profile_name: '',
        description: '',
        geographic_scope: '',
        industrial_sector: '',
        facility_reference: '',
        source_classification: '',
      });
      setShowCreateForm(false);
      setSelectedProfile(created as unknown as MaterialProfileRead);
      void queryClient.invalidateQueries({ queryKey: ['material-explorer', 'profiles'] });
    },
    onError: (err) => {
      setCreateError(getApiError(err).message);
    },
  });

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);
    if (!createForm.material_concept_id.trim() || !createForm.profile_name.trim()) {
      setCreateError('Material concept and profile name are required.');
      return;
    }
    createProfile.mutate({
      material_concept_id: createForm.material_concept_id,
      profile_type: createForm.profile_type,
      profile_name: createForm.profile_name.trim(),
      description: createForm.description ? createForm.description.trim() || null : null,
      geographic_scope: createForm.geographic_scope ? createForm.geographic_scope.trim() || null : null,
      industrial_sector: createForm.industrial_sector ? createForm.industrial_sector.trim() || null : null,
      facility_reference: createForm.facility_reference ? createForm.facility_reference.trim() || null : null,
      source_classification: createForm.source_classification ? createForm.source_classification.trim() || null : null,
    });
  };

  const handleSelectProfile = (profile: MaterialProfileSummary | MaterialProfileRead) => {
    setSelectedProfile(profile as MaterialProfileRead);
  };

  const handleProfileTypeChange = (value: string) => {
    setCreateForm((prev) => ({
      ...prev,
      profile_type: value as 'GLOBAL_REFERENCE' | 'ORGANISATION' | 'FACILITY' | 'BATCH' | 'HISTORICAL',
    }));
  };

  const handleCreateProfile = () => {
    setShowCreateForm((prev) => !prev);
    setCreateError(null);
  };

  const filteredProfiles = profiles.filter((p) => {
    if (search && !p.profile_name.toLowerCase().includes(search.toLowerCase())) return false;
    if (profileType && p.profile_type !== profileType) return false;
    if (materialConceptId && p.material_concept_id !== materialConceptId) return false;
    return true;
  });

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Materials & Resources"
        accent="sage"
        title="Material Explorer"
        description={
          "Search canonical material concepts, browse categories, view profiles and metadata, create and edit profile metadata, inspect scientific properties, evidence, completeness and statistical variability."
        }
        actions={
          <Button
            size="sm"
            variant={showCreateForm ? 'secondary' : 'outline'}
            onClick={handleCreateProfile}
            disabled={!canWrite}
          >
            {showCreateForm ? <X className="h-3.5 w-3.5 mr-1" aria-hidden="true" /> : <Plus className="h-3.5 w-3.5 mr-1" aria-hidden="true" />}
            {showCreateForm ? 'Close' : 'Create profile'}
          </Button>
        }
      />

      {showCreateForm && canWrite && (
        <Card className="p-6 border-circuit-border/50">
          <div className="flex items-start gap-2 mb-4">
            <Plus className="h-4 w-4 text-circuit-accent" aria-hidden="true" />
            <h3 className="font-display text-lg font-medium text-circuit-text">Create Material Profile</h3>
          </div>
          {createError && <Alert variant="error">{createError}</Alert>}
          <form onSubmit={handleCreateSubmit} className="space-y-4">
            <div className="grid gap-4 sm:grid-cols-2">
              <Input
                label="Material concept ID"
                value={createForm.material_concept_id}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, material_concept_id: e.target.value }))
                }
                placeholder="UUID of canonical material concept"
                required
              />
              <div className="space-y-1.5">
                <label className="text-xs font-medium text-circuit-secondary">
                  Profile type
                </label>
                <select
                  value={createForm.profile_type}
                  onChange={(e) => handleProfileTypeChange(e.target.value)}
                  className="field-input"
                >
                  <option value="ORGANISATION">Organisation</option>
                  <option value="GLOBAL_REFERENCE">Global reference</option>
                  <option value="FACILITY">Facility</option>
                  <option value="BATCH">Batch</option>
                  <option value="HISTORICAL">Historical</option>
                </select>
              </div>
              <Input
                label="Profile name"
                value={createForm.profile_name}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, profile_name: e.target.value.trim() }))
                }
                placeholder="e.g. Fly Ash - Portland Cement Plant #3"
                required
              />
              <Input
                label="Description"
                value={createForm.description ?? ''}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, description: e.target.value.trim() || null }))
                }
                placeholder="Profile description"
              />
              <Input
                label="Geographic scope"
                value={createForm.geographic_scope ?? ''}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, geographic_scope: e.target.value.trim() || null }))
                }
                placeholder="e.g. North America"
              />
              <Input
                label="Industrial sector"
                value={createForm.industrial_sector ?? ''}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, industrial_sector: e.target.value.trim() || null }))
                }
                placeholder="e.g. Construction"
              />
              <Input
                label="Facility reference"
                value={createForm.facility_reference ?? ''}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, facility_reference: e.target.value.trim() || null }))
                }
                placeholder="e.g. Portland Plant #3"
              />
              <Input
                label="Source classification"
                value={createForm.source_classification ?? ''}
                onChange={(e) =>
                  setCreateForm((prev) => ({ ...prev, source_classification: e.target.value.trim() || null }))
                }
                placeholder="e.g. PRIMARY_LAB_REPORT"
              />
            </div>
            <div className="flex gap-2 pt-2">
              <Button
                type="submit"
                size="sm"
                variant="secondary"
                isLoading={createProfile.isPending}
              >
                <span className="font-mono text-[10px]">Create profile</span>
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={handleCreateProfile}
              >
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
        {/* Left panel: search & browse */}
        <aside className="min-w-0">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border/70 px-5 py-4">
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
                <h3 className="text-xs font-medium uppercase tracking-[0.14em] text-circuit-secondary">
                  Browse material concepts
                </h3>
              </div>
            </div>
            <div className="px-5 py-4 space-y-4">
              <div className="space-y-2">
                <label className="text-xs font-medium text-circuit-secondary">
                  Search concepts
                </label>
                <Input
                  label="Search concepts"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search material concepts…"
                  className="text-sm"
                />
              </div>

              <div className="space-y-2">
                <label className="text-xs font-medium text-circuit-secondary">
                  Profile type
                </label>
                <select
                  value={profileType ?? ''}
                  onChange={(e) => setProfileType(e.target.value || null)}
                  className="field-input"
                >
                  <option value="">All types</option>
                  <option value="GLOBAL_REFERENCE">Global reference</option>
                  <option value="ORGANISATION">Organisation</option>
                  <option value="FACILITY">Facility</option>
                  <option value="BATCH">Batch</option>
                  <option value="HISTORICAL">Historical</option>
                </select>
              </div>

              <div className="space-y-2">
                <label className="text-xs font-medium text-circuit-secondary">
                  Material concept
                </label>
                <select
                  value={materialConceptId ?? ''}
                  onChange={(e) => setMaterialConceptId(e.target.value || null)}
                  className="field-input"
                >
                  <option value="">All concepts</option>
                  {concepts.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.preferred_name} ({c.canonical_code})
                    </option>
                  ))}
                </select>
              </div>

              <div className="flex items-center justify-between gap-2 pt-4 border-t border-circuit-border/60">
                <span className="text-[10px] text-circuit-secondary">
                  {filteredProfiles.length} of {total} profiles
                </span>
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setSearch('');
                    setProfileType(null);
                    setMaterialConceptId(null);
                  }}
                >
                  Clear filters
                </Button>
              </div>
            </div>
          </Card>

          {conceptsQuery.isLoading && (
            <Card className="p-4">
              <div className="h-4 w-1/2 animate-pulse rounded bg-circuit-surface" />
            </Card>
          )}
        </aside>

        {/* Right panel: profiles list & detail */}
        <main className="min-w-0 flex flex-col">
          {!selectedProfile ? (
            <div className="overflow-y-auto p-3 space-y-3">
              {conceptsQuery.isLoading ? (
                <div className="h-32 animate-pulse rounded-lg border border-circuit-border bg-circuit-surface/40" />
              ) : filteredProfiles.length === 0 ? (
                <div className="rounded-lg border border-dashed border-circuit-border bg-circuit-bg/30 px-4 py-10 text-center">
                  <Microscope className="mx-auto h-6 w-6 text-circuit-secondary" aria-hidden="true" />
                  <p className="mt-2 text-sm font-medium text-circuit-text">
                    No material profiles found
                  </p>
                  <p className="mt-1 text-xs text-circuit-secondary">
                    Adjust your filters or create a new material profile.
                  </p>
                </div>
              ) : (
                <div className="space-y-2">
                  {filteredProfiles.map((profile) => (
                    <Card
                      key={profile.id}
                      className={cn(
                        'cursor-pointer border-circuit-border/60 transition-colors hover:border-circuit-accent/50',
                      )}
                      onClick={() => handleSelectProfile(profile)}
                    >
                      <div className="px-4 py-3">
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <h4 className="font-medium text-circuit-text truncate">
                              {profile.profile_name}
                            </h4>
                            <p className="text-[10px] text-circuit-secondary truncate max-w-[150px]">
                              {profile.material_concept_id}
                            </p>
                          </div>
                          <ProfileStatusBadge status={profile.profile_status} />
                        </div>
                        <div className="mt-1 flex items-center gap-2 text-[10px] text-circuit-secondary">
                          <Badge variant="neutral">
                            {profile.profile_type}
                          </Badge>
                          <span>
                            {profile.observation_count ?? 0} observation{profile.observation_count !== 1 ? 's' : ''}
                          </span>
                        </div>
                      </div>
                    </Card>
                  ))}
                </div>
              )}
            </div>
          ) : (
            <div className="flex flex-col h-full">
              <div className="border-b border-circuit-border/60 px-4 py-3 flex items-center justify-between">
                <div className="flex items-center gap-2">
                  <ChevronRight
                    className="h-4 w-4 text-circuit-secondary"
                    onClick={() => setSelectedProfile(null)}
                    aria-hidden="true"
                  />
                  <h4 className="font-medium text-circuit-text">
                    {selectedProfile.profile_name}
                  </h4>
                </div>
                <div className="flex items-center gap-2">
                  <ProfileStatusBadge status={selectedProfile.profile_status} />
                  {canWrite && (
                    <Button size="sm" variant="outline" onClick={() => {}}>
                      <Edit className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                      Edit
                    </Button>
                  )}
                </div>
              </div>

              <div className="overflow-y-auto p-4 space-y-4">
                <dl className="grid gap-x-4 gap-y-2 text-xs sm:grid-cols-2">
                  <div className="col-span-2">
                    <dt className="text-circuit-secondary">Description</dt>
                    <dd className="text-circuit-text break-all">
                      {selectedProfile.description || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Profile type</dt>
                    <dd className="font-mono text-circuit-text">
                      {selectedProfile.profile_type}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Organisation scope</dt>
                    <dd className="font-mono text-circuit-text">
                      {selectedProfile.organisation_id || 'Global reference'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Geographic scope</dt>
                    <dd className="text-circuit-text">
                      {selectedProfile.geographic_scope || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Industrial sector</dt>
                    <dd className="text-circuit-text">
                      {selectedProfile.industrial_sector || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Facility reference</dt>
                    <dd className="text-circuit-text">
                      {selectedProfile.facility_reference || '—'}
                    </dd>
                  </div>
                  <div>
                    <dt className="text-circuit-secondary">Source classification</dt>
                    <dd className="text-circuit-text">
                      {selectedProfile.source_classification || '—'}
                    </dd>
                  </div>
                  <div className="col-span-2">
                    <dt className="text-circuit-secondary">Created</dt>
                    <dd className="font-mono text-circuit-text">
                      {selectedProfile.created_at}
                    </dd>
                  </div>
                  <div className="col-span-2">
                    <dt className="text-circuit-secondary">Updated</dt>
                    <dd className="font-mono text-circuit-text">
                      {selectedProfile.updated_at}
                    </dd>
                  </div>
                </dl>

                <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
                  <Card className="p-4 border-circuit-border/50">
                    <h5 className="text-xs font-medium uppercase tracking-[0.14em] text-circuit-secondary mb-3">
                      Observations
                    </h5>
                    <p className="text-[10px] text-circuit-secondary">
                      View scientific properties, measurement conditions, evidence,
                      completeness and variability for this profile.
                    </p>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => {
                        // Navigate to material intelligence page for this profile
                      }}
                      className="w-full text-[10px]"
                    >
                      <ArrowRight className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                      View observations
                    </Button>
                  </Card>
                  <Card className="p-4 border-circuit-border/50">
                    <h5 className="text-xs font-medium uppercase tracking-[0.14em] text-circuit-secondary mb-3">
                      Completeness
                    </h5>
                    <p className="text-[10px] text-circuit-secondary">
                      Profile completeness assessment based on verified observations,
                      measurement conditions, evidence linkage and provenance.
                    </p>
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => {
                        // View completeness
                      }}
                      className="w-full text-[10px]"
                    >
                      <ArrowRight className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                      View completeness
                    </Button>
                  </Card>
                </div>
              </div>
            </div>
          )}
        </main>
      </div>
    </PageContainer>
  );
}


