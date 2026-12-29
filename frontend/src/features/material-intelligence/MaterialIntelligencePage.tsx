import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import {
  ArrowLeftRight,
  BarChart3,
  FlaskConical,
  Microscope,
  RefreshCw,
  Shield,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from './api.service';
import { ComparabilityView } from './components/ComparabilityView';
import { MaterialProfileExplorer } from './components/MaterialProfileExplorer';
import { ObservationReviewWorkflow } from './components/ObservationReviewWorkflow';
import { ScientificPropertyViewer } from './components/ScientificPropertyViewer';
import { VariabilityAnalysis } from './components/VariabilityAnalysis';
import {
  formatDateTime,
  profileStatusTone,
  profileTypeLabel,
} from './utils';

type TabId = 'observations' | 'review' | 'variability' | 'comparability';

const TABS: { id: TabId; label: string; icon: typeof FlaskConical }[] = [
  { id: 'observations', label: 'Property Observations', icon: FlaskConical },
  { id: 'review', label: 'Review Workflow', icon: Shield },
  { id: 'variability', label: 'Variability & Completeness', icon: BarChart3 },
  { id: 'comparability', label: 'Comparability', icon: ArrowLeftRight },
];

export function MaterialIntelligencePage() {
  const queryClient = useQueryClient();
  const [selectedProfileId, setSelectedProfileId] = useState<string | null>(null);
  const [selectedObservationId, setSelectedObservationId] = useState<string | null>(
    null,
  );
  const [activeTab, setActiveTab] = useState<TabId>('observations');

  const profileQuery = useQuery({
    queryKey: ['material-intelligence', 'profile', selectedProfileId],
    queryFn: () =>
      materialIntelligenceService.getProfile(selectedProfileId as string),
    enabled: Boolean(selectedProfileId),
  });

  const observationsQuery = useQuery({
    queryKey: ['material-intelligence', 'observations', selectedProfileId],
    queryFn: () =>
      materialIntelligenceService.listObservations(selectedProfileId as string),
    enabled: Boolean(selectedProfileId),
  });

  const definitionsQuery = useQuery({
    queryKey: ['material-intelligence', 'property-definitions'],
    queryFn: () => materialIntelligenceService.listPropertyDefinitions(),
    enabled: Boolean(selectedProfileId),
  });

  const handleDataChanged = () => {
    if (!selectedProfileId) return;
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'profiles'],
    });
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'profile', selectedProfileId],
    });
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'observations', selectedProfileId],
    });
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'statistics', selectedProfileId],
    });
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'completeness', selectedProfileId],
    });
  };

  const handleSelectProfile = (profileId: string) => {
    setSelectedProfileId(profileId);
    setSelectedObservationId(null);
  };

  const profile = profileQuery.data;
  const observations = observationsQuery.data ?? [];
  const propertyDefinitions = definitionsQuery.data ?? [];

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30 [background-size:40px_40px]" />
        <div className="pointer-events-none absolute -right-24 -top-28 h-64 w-64 rounded-full bg-circuit-sage-light blur-3xl" />
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-sage shadow-[0_0_10px_rgba(106,134,62,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-sage-dark">
                Scientific material intelligence
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Microscope className="h-6 w-6 text-circuit-sage-dark" aria-hidden="true" />
              Material Intelligence Workspace
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Explore scientific material profiles, inspect raw and normalised property
              observations with measurement conditions and provenance, analyse variability,
              and assess comparability with explicit reasons.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="lime">Batch 03 · Prompt 02</Badge>
            <Badge variant="cyan">Raw + normalised values</Badge>
            <Badge variant="neutral">Provenance traceable</Badge>
          </div>
        </div>
      </section>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,380px)_minmax(0,1fr)] xl:items-start">
        <aside className="min-w-0">
          <MaterialProfileExplorer
            selectedProfileId={selectedProfileId}
            onSelectProfile={handleSelectProfile}
          />
        </aside>

        <main className="min-w-0 space-y-4">
          {!selectedProfileId ? (
            <Card className="px-5 py-14 text-center">
              <Microscope
                className="mx-auto h-8 w-8 text-circuit-faint"
                aria-hidden="true"
              />
              <h2 className="mt-3 text-base font-semibold text-circuit-text">
                Select a material profile
              </h2>
              <p className="mx-auto mt-1 max-w-md text-xs leading-relaxed text-circuit-muted">
                Choose a profile from the explorer to view scientific property
                observations, measurement conditions, evidence provenance, variability
                statistics, completeness and comparability. If no profiles exist yet,
                create one from the explorer.
              </p>
            </Card>
          ) : profileQuery.isLoading ? (
            <Card className="space-y-4 p-5" aria-label="Loading material profile">
              <div className="h-6 w-2/3 animate-pulse rounded bg-circuit-raised" />
              <div className="h-4 w-1/3 animate-pulse rounded bg-circuit-raised/70" />
              <div className="grid gap-3 sm:grid-cols-3">
                {[0, 1, 2].map((index) => (
                  <div
                    key={index}
                    className="h-16 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40"
                  />
                ))}
              </div>
            </Card>
          ) : profileQuery.error ? (
            <Alert variant="error" title="Unable to load material profile">
              {getApiError(profileQuery.error).message}
            </Alert>
          ) : profile ? (
            <>
              <Card className="overflow-hidden">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
                  <div className="min-w-0">
                    <p className="eyebrow">Selected scientific profile</p>
                    <div className="mt-1 flex flex-wrap items-center gap-2">
                      <h2 className="break-words text-lg font-semibold tracking-tight text-circuit-text">
                        {profile.profile_name}
                      </h2>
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
                    </div>
                    {profile.description ? (
                      <p className="mt-2 max-w-3xl text-xs leading-relaxed text-circuit-muted">
                        {profile.description}
                      </p>
                    ) : null}
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => {
                      void profileQuery.refetch();
                      void observationsQuery.refetch();
                    }}
                    disabled={
                      profileQuery.isFetching || observationsQuery.isFetching
                    }
                  >
                    <RefreshCw
                      className={cn(
                        'h-3.5 w-3.5',
                        (profileQuery.isFetching || observationsQuery.isFetching) &&
                          'animate-spin',
                      )}
                      aria-hidden="true"
                    />
                    Refresh
                  </Button>
                </div>
                <dl className="grid gap-x-6 gap-y-2 px-4 py-3 text-xs sm:grid-cols-2 lg:grid-cols-3 sm:px-5">
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Material concept</dt>
                    <dd className="break-all font-mono text-circuit-text">
                      {profile.material_concept_id}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Organisation scope</dt>
                    <dd className="break-all font-mono text-circuit-text">
                      {profile.organisation_id
                        ? profile.organisation_id
                        : 'Global reference (shared, read-only for ordinary users)'}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Observations</dt>
                    <dd className="font-mono text-circuit-text">
                      {profile.observation_count ?? observations.length}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Geographic scope</dt>
                    <dd className="break-words text-circuit-text">
                      {profile.geographic_scope || '—'}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Industrial sector</dt>
                    <dd className="break-words text-circuit-text">
                      {profile.industrial_sector || '—'}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Facility reference</dt>
                    <dd className="break-words text-circuit-text">
                      {profile.facility_reference || '—'}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Source classification</dt>
                    <dd className="break-words text-circuit-text">
                      {profile.source_classification || '—'}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Created</dt>
                    <dd className="font-mono text-circuit-text">
                      {formatDateTime(profile.created_at)}
                    </dd>
                  </div>
                  <div className="min-w-0">
                    <dt className="text-circuit-faint">Updated</dt>
                    <dd className="font-mono text-circuit-text">
                      {formatDateTime(profile.updated_at)}
                    </dd>
                  </div>
                </dl>
              </Card>

              <div
                className="flex min-w-0 gap-1.5 overflow-x-auto rounded-xl border border-circuit-border bg-circuit-surface/70 p-1.5"
                role="tablist"
                aria-label="Material profile workspace views"
              >
                {TABS.map((tab) => {
                  const Icon = tab.icon;
                  const active = activeTab === tab.id;
                  return (
                    <button
                      key={tab.id}
                      type="button"
                      role="tab"
                      aria-selected={active}
                      id={`material-tab-${tab.id}`}
                      onClick={() => setActiveTab(tab.id)}
                      className={cn(
                        'inline-flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-sage/40',
                        active
                          ? 'bg-circuit-sage-light text-circuit-sage-dark shadow-[inset_0_0_0_1px_rgba(106,134,62,0.35)]'
                          : 'text-circuit-muted hover:bg-white/[0.04] hover:text-circuit-text',
                      )}
                    >
                      <Icon className="h-3.5 w-3.5" aria-hidden="true" />
                      {tab.label}
                    </button>
                  );
                })}
              </div>

              <div
                role="tabpanel"
                aria-labelledby={`material-tab-${activeTab}`}
                className="min-w-0"
              >
                {observationsQuery.isLoading ? (
                  <Card className="space-y-3 p-5" aria-label="Loading observations">
                    <div className="h-20 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40" />
                    <div className="h-20 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40" />
                  </Card>
                ) : observationsQuery.error ? (
                  <Alert variant="error" title="Unable to load property observations">
                    {getApiError(observationsQuery.error).message}
                  </Alert>
                ) : activeTab === 'observations' ? (
                  <ScientificPropertyViewer
                    profile={profile}
                    observations={observations}
                    propertyDefinitions={propertyDefinitions}
                    selectedObservationId={selectedObservationId}
                    onSelectObservation={setSelectedObservationId}
                    onDataChanged={handleDataChanged}
                  />
                ) : activeTab === 'review' ? (
                  <ObservationReviewWorkflow
                    profileId={profile.id}
                    observations={observations}
                    onDataChanged={handleDataChanged}
                  />
                ) : activeTab === 'variability' ? (
                  <VariabilityAnalysis profileId={profile.id} />
                ) : (
                  <ComparabilityView
                    profileId={profile.id}
                    observations={observations}
                    initialObservationId={selectedObservationId}
                  />
                )}
              </div>
            </>
          ) : null}
        </main>
      </div>
    </PageContainer>
  );
}
