import { useParams } from 'react-router-dom';
import { useState } from 'react';
import { Microscope, AlertTriangle, FlaskConical, ClipboardList, Shield, Link2, TrendingUp } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { QualityStatusBadge, DataProvenanceLabel } from '@/components/ui/PredictionConfidence';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { useQuery } from '@tanstack/react-query';
import { cn } from '@/utils/cn';

type TabId = 'overview' | 'properties' | 'evidence' | 'quality' | 'suitability' | 'applications';

interface MaterialObservation {
  id: string;
  property_name: string;
  raw_value: string;
  raw_unit?: string | null;
  canonical_unit?: string | null;
  observation_status: string;
  validation_outcome?: string | null;
  measurement_method?: string | null;
  evidence_record_id?: string | null;
  extraction_version_id?: string | null;
  source_type?: string | null;
  confidence_score?: number | null;
}

interface MaterialProfile {
  id: string;
  profile_name: string;
  profile_type: string;
  profile_status: string;
  description?: string | null;
  material_concept_id: string;
  organisation_id?: string | null;
  geographic_scope?: string | null;
  industrial_sector?: string | null;
  facility_reference?: string | null;
  source_classification?: string | null;
  created_at: string;
  updated_at: string;
}

const TABS: { id: TabId; label: string; icon: React.ElementType }[] = [
  { id: 'overview', label: 'Overview', icon: Microscope },
  { id: 'properties', label: 'Properties', icon: FlaskConical },
  { id: 'evidence', label: 'Evidence', icon: ClipboardList },
  { id: 'quality', label: 'Quality Intelligence', icon: AlertTriangle },
  { id: 'suitability', label: 'Suitability', icon: Shield },
  { id: 'applications', label: 'Applications', icon: TrendingUp },
];

export function MaterialDetailPage() {
  const { materialId } = useParams<{ materialId: string }>();
  const [activeTab, setActiveTab] = useState<TabId>('overview');

  const profileQuery = useQuery({
    queryKey: ['material-intelligence', 'profile', materialId],
    queryFn: () => materialIntelligenceService.getProfile(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });

  const observationsQuery = useQuery({
    queryKey: ['material-intelligence', 'observations', materialId],
    queryFn: () => materialIntelligenceService.listObservations(materialId as string),
    enabled: Boolean(materialId),
    staleTime: 60_000,
  });

  const isLoading = profileQuery.isPending || observationsQuery.isPending;
  const profile = profileQuery.data;
  const observations = observationsQuery.data ?? [];

  if (!materialId) {
    return (
      <PageContainer className="max-w-2xl">
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Materials & Resources" accent="sage" title="Material Not Specified" />
        <Card className="p-8 text-center">
          <Microscope className="mx-auto h-8 w-8 text-circuit-muted" aria-hidden="true" />
          <h2 className="mt-3 text-base font-semibold text-circuit-text">No material selected</h2>
        </Card>
      </PageContainer>
    );
  }

  if (isLoading) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Materials & Resources" accent="sage" title="Loading Material" />
        <LoadingState label="Loading material profile…" className="py-16" />
      </PageContainer>
    );
  }

  if (!profile) {
    return (
      <PageContainer>
        <PageHeader breadcrumb={<Breadcrumbs />} eyebrow="Materials & Resources" accent="sage" title="Material Not Found" />
        <Card className="p-8 text-center">
          <Microscope className="mx-auto h-8 w-8 text-circuit-muted" aria-hidden="true" />
          <h2 className="mt-3 text-base font-semibold text-circuit-text">Material not found</h2>
          <p className="mt-1 text-sm text-circuit-muted">No material profile matches this ID.</p>
        </Card>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Materials & Resources"
        accent="sage"
        title={profile.profile_name}
        description={profile.description || 'Canonical material profile with properties, evidence, quality intelligence, and suitability.'}
        meta={profile.material_concept_id}
        actions={
          <div className="flex items-center gap-2">
            <Button size="sm" variant="outline" onClick={() => {}}>
              Edit Profile
            </Button>
          </div>
        }
      />

      <div
        className="flex min-w-0 gap-1.5 overflow-x-auto rounded-xl border border-circuit-border bg-circuit-surface/60 p-1.5"
        role="tablist"
        aria-label="Material profile tabs"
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
              id={`material-detail-tab-${tab.id}`}
              onClick={() => setActiveTab(tab.id)}
              className={cn(
                'inline-flex shrink-0 items-center gap-2 rounded-lg px-3 py-2 text-xs font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-sage/40',
                active
                  ? 'bg-circuit-sage-light text-circuit-sage-dark shadow-[inset_0_0_0_1px_rgba(106,134,62,0.35)]'
                  : 'text-circuit-muted hover:bg-circuit-bg/60 hover:text-circuit-text',
              )}
            >
              <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              {tab.label}
            </button>
          );
        })}
      </div>

      <div role="tabpanel" aria-labelledby={`material-detail-tab-${activeTab}`} className="min-w-0">
        {activeTab === 'overview' && (
          <MaterialOverviewTab profile={profile} observations={observations} />
        )}
        {activeTab === 'properties' && (
          <MaterialPropertiesTab observations={observations} />
        )}
        {activeTab === 'evidence' && (
          <MaterialEvidenceTab observations={observations} />
        )}
        {activeTab === 'quality' && (
          <MaterialQualityTab observations={observations} />
        )}
        {activeTab === 'suitability' && (
          <MaterialSuitabilityTab />
        )}
        {activeTab === 'applications' && (
          <MaterialApplicationsTab />
        )}
      </div>
    </PageContainer>
  );
}

function MaterialOverviewTab({ profile, observations }: { profile: MaterialProfile; observations: MaterialObservation[] }) {
  const verified = observations.filter((o) => o.observation_status === 'VERIFIED').length;
  const pending = observations.filter((o) => o.observation_status === 'PENDING_REVIEW').length;

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Total Observations</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">{observations.length}</p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Verified</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">{verified}</p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Pending Review</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">{pending}</p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Profile Type</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">{profile.profile_type}</p>
        </Card>
      </div>

      <Card className="p-5">
        <div className="space-y-1">
          <p className="eyebrow">Profile Summary</p>
          <span className="section-rule-sage" aria-hidden="true" />
        </div>
        <dl className="grid gap-x-4 gap-y-2 text-xs sm:grid-cols-2">
          <div className="col-span-2">
            <dt className="text-circuit-muted">Description</dt>
            <dd className="text-circuit-text">{profile.description || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-muted">Organisation Scope</dt>
            <dd className="font-mono text-circuit-text">{profile.organisation_id || 'Global reference'}</dd>
          </div>
          <div>
            <dt className="text-circuit-muted">Geographic Scope</dt>
            <dd className="text-circuit-text">{profile.geographic_scope || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-muted">Industrial Sector</dt>
            <dd className="text-circuit-text">{profile.industrial_sector || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-muted">Facility Reference</dt>
            <dd className="text-circuit-text">{profile.facility_reference || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-muted">Source Classification</dt>
            <dd className="text-circuit-text">{profile.source_classification || '—'}</dd>
          </div>
        </dl>
      </Card>
    </div>
  );
}

function MaterialPropertiesTab({ observations }: { observations: MaterialObservation[] }) {
  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="space-y-1">
          <p className="eyebrow">Properties</p>
          <span className="section-rule-sage" aria-hidden="true" />
        </div>
      </div>
      {observations.length === 0 ? (
        <EmptyState compact icon={FlaskConical} title="No properties" description="This material profile has no recorded observations yet." />
      ) : (
        <div className="overflow-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-circuit-border text-xs text-circuit-muted uppercase tracking-wider">
                <th className="pb-3 pr-4 text-left">Property</th>
                <th className="pb-3 pr-4 text-left">Value</th>
                <th className="pb-3 pr-4 text-left">Unit</th>
                <th className="pb-3 pr-4 text-left">Status</th>
                <th className="pb-3 pr-4 text-left">Method</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-circuit-border/60">
              {observations.map((o) => (
                <tr key={o.id} className="text-circuit-text">
                  <td className="py-3 pr-4 font-mono text-xs">{o.property_name}</td>
                  <td className="py-3 pr-4 font-mono text-xs">{o.raw_value}</td>
                  <td className="py-3 pr-4 font-mono text-xs text-circuit-muted">{o.raw_unit || '—'}</td>
                  <td className="py-3 pr-4 font-mono text-xs">
                    <QualityStatusBadge status={mapStatus(o.observation_status)} />
                  </td>
                  <td className="py-3 pr-4 font-mono text-xs text-circuit-muted">{o.measurement_method || '—'}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

function MaterialEvidenceTab({ observations }: { observations: MaterialObservation[] }) {
  const withEvidence = observations.filter((o) => o.evidence_record_id || o.extraction_version_id);

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="space-y-1">
          <p className="eyebrow">Evidence & Provenance</p>
          <span className="section-rule-sage" aria-hidden="true" />
        </div>
        <p className="font-mono text-[10px] text-circuit-muted">
          {withEvidence.length} of {observations.length} observations have provenance links
        </p>
      </div>
      {observations.length === 0 ? (
        <EmptyState compact icon={ClipboardList} title="No evidence" description="No evidence records linked to this material." />
      ) : (
        <div className="space-y-3">
          {observations.map((o) => (
            <Card key={o.id} className="p-4">
              <div className="flex items-center justify-between gap-2">
                <div className="min-w-0">
                  <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-muted">
                    {o.property_name}
                  </p>
                  <p className="text-sm text-circuit-text">
                    {o.raw_value} {o.raw_unit || ''}
                  </p>
                </div>
                <DataProvenanceLabel
                  source={o.source_type || undefined}
                  extractionVersion={o.extraction_version_id || undefined}
                  evidenceRecord={o.evidence_record_id || undefined}
                  confidence={o.confidence_score || undefined}
                />
              </div>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}

function MaterialQualityTab({ observations }: { observations: MaterialObservation[] }) {
  const anomalies = observations.filter((o) => o.validation_outcome === 'INVALID' || o.validation_outcome === 'REQUIRES_REVIEW');

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-2 mb-4">
        <div className="space-y-1">
          <p className="eyebrow">Quality Intelligence</p>
          <span className="section-rule-sage" aria-hidden="true" />
        </div>
        <Button size="sm" variant="outline" onClick={() => {}}>
          Run Quality Analysis
        </Button>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 md:grid-cols-4">
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Anomalies Detected</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">{anomalies.length}</p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Anomalies Reviewed</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">
            {observations.filter((o) => o.validation_outcome === 'VALID').length}
          </p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Quality Score</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">
            {observations.length > 0 ? ((observations.filter((o) => o.validation_outcome === 'VALID').length / observations.length) * 100).toFixed(0) : '—'}%
          </p>
        </Card>
        <Card className="p-5">
          <p className="text-[10px] font-medium uppercase tracking-[0.14em] text-circuit-muted">Data Sufficiency</p>
          <p className="mt-1 font-mono text-2xl text-circuit-text">
            {observations.length >= 30 ? 'Sufficient' : 'Insufficient'}
          </p>
          {observations.length < 30 && (
            <p className="mt-1 text-[10px] text-circuit-warning">
              Need {30 - observations.length} more observations for trained predictions
            </p>
          )}
        </Card>
      </div>

      {anomalies.length > 0 ? (
        <Card className="p-5">
          <div className="space-y-1">
            <p className="eyebrow">Anomalies Requiring Review</p>
            <span className="section-rule-sage" aria-hidden="true" />
          </div>
          <ul className="divide-y divide-circuit-border">
            {anomalies.map((o) => (
              <li key={o.id} className="py-3">
                <div className="flex items-center justify-between gap-2">
                  <div className="min-w-0">
                    <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-muted">
                      {o.property_name}
                    </p>
                    <p className="text-sm text-circuit-text">{o.validation_outcome}</p>
                  </div>
                  <QualityStatusBadge status="anomalous" />
                </div>
              </li>
            ))}
          </ul>
        </Card>
      ) : (
        <EmptyState compact icon={AlertTriangle} title="No anomalies" description="No quality anomalies requiring review." />
      )}
    </div>
  );
}

function MaterialSuitabilityTab() {
  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <p className="eyebrow">Suitability</p>
        <span className="section-rule-sage" aria-hidden="true" />
      </div>
      <Card className="p-8 text-center">
        <Link2 className="mx-auto h-8 w-8 text-circuit-muted" aria-hidden="true" />
        <h3 className="mt-3 text-base font-semibold text-circuit-text">Suitability Assessments</h3>
        <p className="mt-1 text-sm text-circuit-muted">
          View suitability assessments for this material against industrial applications.
        </p>
        <Button size="sm" variant="secondary" onClick={() => {}}>
          Run New Assessment
        </Button>
      </Card>
    </div>
  );
}

function MaterialApplicationsTab() {
  return (
    <div className="space-y-6">
      <div className="space-y-1">
        <p className="eyebrow">Applications</p>
        <span className="section-rule-sage" aria-hidden="true" />
      </div>
      <Card className="p-8 text-center">
        <TrendingUp className="mx-auto h-8 w-8 text-circuit-muted" aria-hidden="true" />
        <h3 className="mt-3 text-base font-semibold text-circuit-text">Material-to-Application</h3>
        <p className="mt-1 text-sm text-circuit-muted">
          Discover industrial applications where this material may be suitable.
        </p>
        <Button size="sm" variant="secondary" onClick={() => {}}>
          Explore Applications
        </Button>
      </Card>
    </div>
  );
}

function mapStatus(status: string): 'verified' | 'pending_review' | 'anomalous' | 'rejected' | 'superseded' {
  const map: Record<string, 'verified' | 'pending_review' | 'anomalous' | 'rejected' | 'superseded'> = {
    VERIFIED: 'verified',
    PENDING_REVIEW: 'pending_review',
    REJECTED: 'rejected',
    SUPERSEDED: 'superseded',
  };
  return map[status] ?? 'pending_review';
}

