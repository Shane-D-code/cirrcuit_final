import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ChevronLeft,
  ChevronRight,
  Database,
  Plus,
  RefreshCw,
  Search,
  X,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { useAuthStore } from '@/stores/authStore';
import type {
  MaterialConcept,
  MaterialProfileSummary,
  ProfileType,
} from '@/types/material-intelligence';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from '../api.service';
import { profileStatusTone, profileTypeLabel } from '../utils';

const PROFILE_TYPES: ProfileType[] = [
  'ORGANISATION',
  'FACILITY',
  'BATCH',
  'HISTORICAL',
  'GLOBAL_REFERENCE',
];

interface MaterialProfileExplorerProps {
  selectedProfileId: string | null;
  onSelectProfile: (profileId: string) => void;
}

interface ProfileFormState {
  material_concept_id: string;
  profile_type: ProfileType;
  profile_name: string;
  description: string;
  geographic_scope: string;
  industrial_sector: string;
  facility_reference: string;
  source_classification: string;
}

const EMPTY_PROFILE_FORM: ProfileFormState = {
  material_concept_id: '',
  profile_type: 'ORGANISATION',
  profile_name: '',
  description: '',
  geographic_scope: '',
  industrial_sector: '',
  facility_reference: '',
  source_classification: '',
};

export function MaterialProfileExplorer({
  selectedProfileId,
  onSelectProfile,
}: MaterialProfileExplorerProps) {
  const queryClient = useQueryClient();
  const user = useAuthStore((state) => state.user);
  const canWrite =
    user?.role === 'ADMIN' || user?.role === 'ANALYST' || user?.role === 'OPERATOR';
  const canCreateGlobal = user?.role === 'ADMIN';

  const [profileTypeFilter, setProfileTypeFilter] = useState<string>('');
  const [searchTerm, setSearchTerm] = useState('');
  const [page, setPage] = useState(1);
  const [showCreate, setShowCreate] = useState(false);
  const [form, setForm] = useState<ProfileFormState>(EMPTY_PROFILE_FORM);
  const [formError, setFormError] = useState<string | null>(null);

  const [showConceptForm, setShowConceptForm] = useState(false);
  const [conceptError, setConceptError] = useState<string | null>(null);
  const [conceptForm, setConceptForm] = useState({
    canonical_code: '',
    preferred_name: '',
    description: '',
  });

  const profilesQuery = useQuery({
    queryKey: ['material-intelligence', 'profiles', profileTypeFilter, page],
    queryFn: () =>
      materialIntelligenceService.listProfiles({
        profile_type: profileTypeFilter || undefined,
        page,
        page_size: 20,
      }),
  });

  const conceptsQuery = useQuery({
    queryKey: ['material-intelligence', 'material-concepts'],
    queryFn: () => materialIntelligenceService.listMaterialConcepts(),
  });

  const createProfileMutation = useMutation({
    mutationFn: materialIntelligenceService.createProfile,
    onSuccess: (created) => {
      setFormError(null);
      setForm(EMPTY_PROFILE_FORM);
      setShowCreate(false);
      queryClient.invalidateQueries({
        queryKey: ['material-intelligence', 'profiles'],
      });
      queryClient.invalidateQueries({
        queryKey: ['material-intelligence', 'profile', created.id],
      });
      onSelectProfile(created.id);
    },
    onError: (error) => setFormError(getApiError(error).message),
  });

  const createConceptMutation = useMutation({
    mutationFn: materialIntelligenceService.createMaterialConcept,
    onSuccess: (created: MaterialConcept) => {
      setConceptError(null);
      setConceptForm({ canonical_code: '', preferred_name: '', description: '' });
      setShowConceptForm(false);
      queryClient.setQueryData<MaterialConcept[]>(
        ['material-intelligence', 'material-concepts'],
        (existing) =>
          existing
            ? [...existing, created].sort((a, b) =>
                a.preferred_name.localeCompare(b.preferred_name),
              )
            : [created],
      );
      setForm((prev) => ({ ...prev, material_concept_id: created.id }));
    },
    onError: (error) => setConceptError(getApiError(error).message),
  });

  const profiles = profilesQuery.data?.items ?? [];
  const total = profilesQuery.data?.total ?? 0;
  const totalPages = profilesQuery.data?.total_pages ?? 0;
  const concepts = conceptsQuery.data ?? [];

  const filteredProfiles = searchTerm.trim()
    ? profiles.filter((profile) => {
        const needle = searchTerm.trim().toLowerCase();
        return (
          profile.profile_name.toLowerCase().includes(needle) ||
          profile.profile_type.toLowerCase().includes(needle) ||
          profile.profile_status.toLowerCase().includes(needle)
        );
      })
    : profiles;

  const selectedConceptId =
    form.material_concept_id || concepts[0]?.id || '';

  const handleProfileSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    if (!form.profile_name.trim()) {
      setFormError('Profile name is required.');
      return;
    }
    if (!selectedConceptId) {
      setFormError('Select or create a material concept first.');
      return;
    }
    const payload = {
      material_concept_id: selectedConceptId,
      profile_type: form.profile_type,
      profile_name: form.profile_name.trim(),
      description: form.description.trim() || null,
      geographic_scope: form.geographic_scope.trim() || null,
      industrial_sector: form.industrial_sector.trim() || null,
      facility_reference: form.facility_reference.trim() || null,
      source_classification: form.source_classification.trim() || null,
    };
    createProfileMutation.mutate(payload);
  };

  const handleConceptSubmit = () => {
    setConceptError(null);
    if (
      !conceptForm.canonical_code.trim() ||
      !conceptForm.preferred_name.trim()
    ) {
      setConceptError('Canonical code and preferred name are required.');
      return;
    }
    createConceptMutation.mutate({
      canonical_code: conceptForm.canonical_code.trim(),
      preferred_name: conceptForm.preferred_name.trim(),
      description: conceptForm.description.trim() || null,
    });
  };

  return (
    <Card className="flex flex-col overflow-hidden">
      <div className="border-b border-circuit-border/80 px-4 py-4 sm:px-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0">
            <p className="eyebrow">Scientific material profiles</p>
            <h2 className="mt-1 text-base font-semibold tracking-tight text-circuit-text">
              Material Profile Explorer
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
              Browse traceable profiles by scope, material concept and lifecycle status.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              aria-label="Refresh material profiles"
              onClick={() => void profilesQuery.refetch()}
              disabled={profilesQuery.isFetching}
            >
              <RefreshCw
                className={cn('h-3.5 w-3.5', profilesQuery.isFetching && 'animate-spin')}
                aria-hidden="true"
              />
            </Button>
            {canWrite ? (
              <Button
                size="sm"
                variant={showCreate ? 'secondary' : 'primary'}
                onClick={() => setShowCreate((prev) => !prev)}
              >
                {showCreate ? (
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {showCreate ? 'Close' : 'New profile'}
              </Button>
            ) : null}
          </div>
        </div>
      </div>

      {showCreate && canWrite ? (
        <div className="border-b border-circuit-border/80 bg-circuit-void/35 px-4 py-4 sm:px-5">
          <form onSubmit={handleProfileSubmit} className="space-y-4" noValidate>
            {formError ? <Alert variant="error">{formError}</Alert> : null}

            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                label="Profile name"
                value={form.profile_name}
                onChange={(event) =>
                  setForm((prev) => ({ ...prev, profile_name: event.target.value }))
                }
                placeholder="Fly Ash — Portland Cement"
                required
              />
              <div className="space-y-1.5">
                <label htmlFor="profile-type" className="field-label">
                  Profile scope
                </label>
                <select
                  id="profile-type"
                  className="field-input"
                  value={form.profile_type}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      profile_type: event.target.value as ProfileType,
                    }))
                  }
                >
                  {PROFILE_TYPES.filter(
                    (type) => type !== 'GLOBAL_REFERENCE' || canCreateGlobal,
                  ).map((type) => (
                    <option key={type} value={type}>
                      {profileTypeLabel(type)}
                    </option>
                  ))}
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <div className="flex items-center justify-between gap-2">
                <label htmlFor="material-concept" className="field-label">
                  Material concept
                </label>
                <button
                  type="button"
                  className="text-[11px] font-medium text-circuit-emerald underline-offset-2 hover:underline"
                  onClick={() => setShowConceptForm((prev) => !prev)}
                >
                  {showConceptForm ? 'Cancel new concept' : 'New material concept'}
                </button>
              </div>
              {conceptsQuery.isLoading ? (
                <p className="text-xs text-circuit-faint">Loading material concepts…</p>
              ) : concepts.length === 0 ? (
                <p className="rounded-lg border border-dashed border-circuit-border-strong px-3 py-2 text-xs text-circuit-muted">
                  No material concepts exist yet. Create one below to attach a profile.
                </p>
              ) : (
                <select
                  id="material-concept"
                  className="field-input"
                  value={selectedConceptId}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      material_concept_id: event.target.value,
                    }))
                  }
                >
                  {concepts.map((concept) => (
                    <option key={concept.id} value={concept.id}>
                      {concept.preferred_name} ({concept.canonical_code})
                    </option>
                  ))}
                </select>
              )}
              {conceptsQuery.error ? (
                <p className="field-error">
                  {getApiError(conceptsQuery.error).message}
                </p>
              ) : null}
            </div>

            {showConceptForm ? (
              <div className="space-y-3 rounded-lg border border-circuit-border bg-circuit-raised/40 p-3">
                <p className="text-xs font-semibold text-circuit-text">
                  Create canonical material concept
                </p>
                {conceptError ? <Alert variant="error">{conceptError}</Alert> : null}
                <div className="grid gap-3 sm:grid-cols-2">
                  <Input
                    label="Canonical code"
                    value={conceptForm.canonical_code}
                    onChange={(event) =>
                      setConceptForm((prev) => ({
                        ...prev,
                        canonical_code: event.target.value,
                      }))
                    }
                    placeholder="MAT-FLY-ASH"
                  />
                  <Input
                    label="Preferred name"
                    value={conceptForm.preferred_name}
                    onChange={(event) =>
                      setConceptForm((prev) => ({
                        ...prev,
                        preferred_name: event.target.value,
                      }))
                    }
                    placeholder="Fly ash"
                  />
                </div>
                <Input
                  label="Description (optional)"
                  value={conceptForm.description}
                  onChange={(event) =>
                    setConceptForm((prev) => ({
                      ...prev,
                      description: event.target.value,
                    }))
                  }
                  placeholder="Coal combustion by-product"
                />
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={handleConceptSubmit}
                  isLoading={createConceptMutation.isPending}
                >
                  Save concept
                </Button>
              </div>
            ) : null}

            <Textarea
              label="Description (optional)"
              value={form.description}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, description: event.target.value }))
              }
              placeholder="Scientific scope, application or provenance context"
            />

            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                label="Geographic scope (optional)"
                value={form.geographic_scope}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    geographic_scope: event.target.value,
                  }))
                }
                placeholder="North America"
              />
              <Input
                label="Industrial sector (optional)"
                value={form.industrial_sector}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    industrial_sector: event.target.value,
                  }))
                }
                placeholder="Construction"
              />
              <Input
                label="Facility reference (optional)"
                value={form.facility_reference}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    facility_reference: event.target.value,
                  }))
                }
                placeholder="Plant #3"
              />
              <Input
                label="Source classification (optional)"
                value={form.source_classification}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    source_classification: event.target.value,
                  }))
                }
                placeholder="PRIMARY_LAB_REPORT"
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <Button
                type="submit"
                size="sm"
                isLoading={createProfileMutation.isPending}
              >
                Create profile
              </Button>
              <p className="text-[11px] text-circuit-faint">
                Profiles are scoped to your organisation; global references require an administrator.
              </p>
            </div>
          </form>
        </div>
      ) : null}

      <div className="space-y-3 border-b border-circuit-border/70 px-4 py-3 sm:px-5">
        <div className="grid gap-2 sm:grid-cols-[minmax(0,1fr)_170px]">
          <div className="relative">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-circuit-faint"
              aria-hidden="true"
            />
            <input
              type="search"
              aria-label="Search material profiles"
              className="field-input pl-9"
              placeholder="Search this page by name or scope"
              value={searchTerm}
              onChange={(event) => setSearchTerm(event.target.value)}
            />
          </div>
          <select
            aria-label="Filter profiles by type"
            className="field-input"
            value={profileTypeFilter}
            onChange={(event) => {
              setProfileTypeFilter(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All profile types</option>
            {PROFILE_TYPES.map((type) => (
              <option key={type} value={type}>
                {profileTypeLabel(type)}
              </option>
            ))}
          </select>
        </div>
        <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
          {total} {total === 1 ? 'profile' : 'profiles'} · page {page}
          {totalPages > 0 ? ` of ${totalPages}` : ''}
        </p>
      </div>

      <div className="flex-1 space-y-2 p-3 sm:p-4">
        {profilesQuery.isLoading ? (
          <div className="space-y-2" aria-label="Loading material profiles">
            {[0, 1, 2].map((index) => (
              <div
                key={index}
                className="h-20 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40"
              />
            ))}
          </div>
        ) : profilesQuery.error ? (
          <Alert variant="error" title="Unable to load profiles">
            {getApiError(profilesQuery.error).message}
          </Alert>
        ) : filteredProfiles.length === 0 ? (
          <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/25 px-4 py-8 text-center">
            <Database className="mx-auto h-5 w-5 text-circuit-faint" aria-hidden="true" />
            <p className="mt-2 text-sm font-medium text-circuit-text">
              {searchTerm ? 'No profiles match this search' : 'No material profiles yet'}
            </p>
            <p className="mt-1 text-xs text-circuit-muted">
              {canWrite
                ? 'Create a profile to start recording scientific observations.'
                : 'Profiles created by your organisation will appear here.'}
            </p>
          </div>
        ) : (
          filteredProfiles.map((profile: MaterialProfileSummary) => {
            const selected = profile.id === selectedProfileId;
            return (
              <button
                key={profile.id}
                type="button"
                aria-pressed={selected}
                onClick={() => onSelectProfile(profile.id)}
                className={cn(
                  'w-full rounded-lg border px-3.5 py-3 text-left transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40',
                  selected
                    ? 'border-circuit-emerald/45 bg-circuit-emerald/[0.08] shadow-[inset_2px_0_0_0_#a3e635]'
                    : 'border-circuit-border bg-circuit-void/30 hover:border-circuit-border-strong hover:bg-circuit-raised/50',
                )}
              >
                <span className="flex items-start justify-between gap-2">
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-circuit-text">
                      {profile.profile_name}
                    </span>
                    <span className="mt-1 flex flex-wrap items-center gap-1.5">
                      <Badge
                        variant={
                          profile.profile_type === 'GLOBAL_REFERENCE'
                            ? 'cyan'
                            : 'neutral'
                        }
                      >
                        {profileTypeLabel(profile.profile_type)}
                      </Badge>
                      <Badge variant={profileStatusTone(profile.profile_status)}>
                        {profile.profile_status}
                      </Badge>
                    </span>
                  </span>
                  <span className="shrink-0 text-right">
                    <span className="block font-mono text-sm text-circuit-lime">
                      {profile.observation_count ?? 0}
                    </span>
                    <span className="block font-mono text-[9px] uppercase tracking-[0.12em] text-circuit-faint">
                      obs
                    </span>
                  </span>
                </span>
                <span className="mt-2 block truncate font-mono text-[10px] uppercase tracking-[0.1em] text-circuit-faint">
                  {profile.organisation_id
                    ? `Org ${profile.organisation_id.slice(0, 8)}…`
                    : 'Global reference'}
                </span>
              </button>
            );
          })
        )}
      </div>

      <div className="flex items-center justify-between gap-2 border-t border-circuit-border/80 px-4 py-3 sm:px-5">
        <Button
          size="sm"
          variant="secondary"
          disabled={page <= 1}
          onClick={() => setPage((prev) => Math.max(1, prev - 1))}
        >
          <ChevronLeft className="h-3.5 w-3.5" aria-hidden="true" />
          Previous
        </Button>
        <span className="font-mono text-[10px] uppercase tracking-[0.12em] text-circuit-faint">
          Showing {profiles.length} of {total}
        </span>
        <Button
          size="sm"
          variant="secondary"
          disabled={totalPages === 0 || page >= totalPages}
          onClick={() => setPage((prev) => prev + 1)}
        >
          Next
          <ChevronRight className="h-3.5 w-3.5" aria-hidden="true" />
        </Button>
      </div>
    </Card>
  );
}
