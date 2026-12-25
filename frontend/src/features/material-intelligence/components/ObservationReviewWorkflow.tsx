import { useState, type FormEvent } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  Check,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  Clock,
  GitBranch,
  History,
  Send,
  Shield,
  X,
  XCircle,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { useAuthStore } from '@/stores/authStore';
import type {
  MaterialPropertyObservationRead,
  ObservationCreateInput,
  ObservationStatus,
  ObservationVersionRead,
  SupersedeObservationInput,
} from '@/types/material-intelligence';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from '../api.service';
import {
  formatBasis,
  formatDateTime,
  formatMeasurement,
  observationStatusLabel,
  observationStatusTone,
} from '../utils';

interface ObservationReviewWorkflowProps {
  profileId: string;
  observations: MaterialPropertyObservationRead[];
  onDataChanged: () => void;
}

type StatusFilter = 'ALL' | ObservationStatus;

const STATUS_FILTERS: { value: StatusFilter; label: string }[] = [
  { value: 'ALL', label: 'All' },
  { value: 'UNVERIFIED', label: 'Unverified' },
  { value: 'PENDING_REVIEW', label: 'Pending review' },
  { value: 'VERIFIED', label: 'Verified' },
  { value: 'REJECTED', label: 'Rejected' },
  { value: 'SUPERSEDED', label: 'Superseded' },
];

function VersionHistoryPanel({
  observationId,
  enabled,
}: {
  observationId: string;
  enabled: boolean;
}) {
  const versionsQuery = useQuery({
    queryKey: ['material-intelligence', 'observation-versions', observationId],
    queryFn: () => materialIntelligenceService.getObservationVersions(observationId),
    enabled,
  });

  if (!enabled) return null;

  if (versionsQuery.isLoading) {
    return (
      <div className="mt-3 space-y-2 border-t border-circuit-border/70 pt-3">
        <p className="text-xs text-circuit-faint">Loading version history…</p>
        <div className="h-16 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40" />
      </div>
    );
  }

  if (versionsQuery.error) {
    return (
      <div className="mt-3 border-t border-circuit-border/70 pt-3">
        <Alert variant="error" title="Unable to load version history">
          {getApiError(versionsQuery.error).message}
        </Alert>
      </div>
    );
  }

  const versions = versionsQuery.data ?? [];

  return (
    <div className="mt-3 space-y-2 border-t border-circuit-border/70 pt-3">
      <div className="flex items-center gap-2">
        <History className="h-3.5 w-3.5 text-circuit-cyan" aria-hidden="true" />
        <h4 className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
          Immutable observation versions
        </h4>
      </div>
      {versions.length === 0 ? (
        <p className="text-xs text-circuit-muted">
          No versions recorded yet. Superseding this observation writes an immutable
          audit snapshot while preserving the original values and review status.
        </p>
      ) : (
        <ol className="space-y-2">
          {versions.map((version: ObservationVersionRead) => (
            <li
              key={version.id}
              className="rounded-lg border border-circuit-border bg-circuit-void/35 px-3 py-2.5"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant="cyan">v{version.version_number}</Badge>
                  <Badge variant={observationStatusTone(version.review_status)}>
                    {observationStatusLabel(version.review_status)}
                  </Badge>
                </div>
                <span className="font-mono text-[10px] text-circuit-faint">
                  {formatDateTime(version.created_at)}
                </span>
              </div>
              <dl className="mt-2 grid gap-x-4 gap-y-1 text-xs sm:grid-cols-2">
                <div className="flex justify-between gap-2">
                  <dt className="text-circuit-faint">Snapshot raw value</dt>
                  <dd className="font-mono text-circuit-text">{version.raw_value}</dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-circuit-faint">Snapshot normalised value</dt>
                  <dd className="font-mono text-circuit-text">
                    {formatMeasurement(version.numeric_value, version.canonical_unit)}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-circuit-faint">Measurement basis</dt>
                  <dd className="font-mono text-circuit-text">
                    {formatBasis(version.measurement_basis)}
                  </dd>
                </div>
                <div className="flex justify-between gap-2">
                  <dt className="text-circuit-faint">Evidence preserved</dt>
                  <dd className="font-mono text-circuit-text">
                    {version.evidence_id ? 'Yes' : 'No'}
                  </dd>
                </div>
              </dl>
              <div className="mt-2 border-t border-circuit-border/60 pt-2 text-xs">
                <p className="text-circuit-faint">Correction reason</p>
                <p className="mt-0.5 whitespace-pre-wrap text-circuit-text">
                  {version.correction_reason || 'No reason recorded'}
                </p>
                <p className="mt-1 break-all font-mono text-[10px] text-circuit-faint">
                  Version ID {version.id}
                  {version.corrected_by_user_id
                    ? ` · corrected by ${version.corrected_by_user_id}`
                    : ''}
                </p>
              </div>
            </li>
          ))}
        </ol>
      )}
    </div>
  );
}

interface ReviewCardProps {
  observation: MaterialPropertyObservationRead;
  canWrite: boolean;
  onDataChanged: () => void;
}

function ObservationReviewCard({
  observation,
  canWrite,
  onDataChanged,
}: ReviewCardProps) {
  const queryClient = useQueryClient();
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);
  const [showSupersedeForm, setShowSupersedeForm] = useState(false);
  const [showVersions, setShowVersions] = useState(false);
  const [correctionReason, setCorrectionReason] = useState('');
  const [createReplacement, setCreateReplacement] = useState(false);
  const [replacement, setReplacement] = useState({
    raw_value: '',
    numeric_value: '',
    normalised_value: '',
    raw_unit: '',
    canonical_unit: '',
    measurement_basis: '',
  });
  const [formError, setFormError] = useState<string | null>(null);

  const reviewMutation = useMutation({
    mutationFn: (confirmed?: boolean) =>
      materialIntelligenceService.reviewObservation(observation.id, confirmed),
    onSuccess: (updated) => {
      setError(null);
      setSuccess(
        `Observation status updated to ${observationStatusLabel(updated.observation_status)}.`,
      );
      onDataChanged();
    },
    onError: (err) => {
      setSuccess(null);
      setError(getApiError(err).message);
    },
  });

  const supersedeMutation = useMutation({
    mutationFn: (payload: SupersedeObservationInput) =>
      materialIntelligenceService.supersedeObservation(observation.id, payload),
    onSuccess: (result) => {
      setError(null);
      const replaced = result.id !== observation.id;
      setSuccess(
        replaced
          ? `Original observation superseded and replacement observation ${result.id.slice(0, 8)}… created with a new audit version.`
          : 'Observation superseded. Original values and review status were preserved in the immutable version history.',
      );
      setShowSupersedeForm(false);
      setPromotedVersions();
      onDataChanged();
    },
    onError: (err) => {
      setSuccess(null);
      setError(getApiError(err).message);
    },
  });

  const setPromotedVersions = () => {
    setShowVersions(true);
    void queryClient.invalidateQueries({
      queryKey: ['material-intelligence', 'observation-versions', observation.id],
    });
  };

  const openSupersedeForm = () => {
    setFormError(null);
    setError(null);
    setSuccess(null);
    setCorrectionReason('');
    setCreateReplacement(false);
    setReplacement({
      raw_value: observation.raw_value,
      numeric_value:
        observation.numeric_value !== null ? String(observation.numeric_value) : '',
      normalised_value:
        observation.normalised_value !== null
          ? String(observation.normalised_value)
          : '',
      raw_unit: observation.raw_unit ?? '',
      canonical_unit: observation.canonical_unit ?? '',
      measurement_basis: observation.measurement_basis ?? '',
    });
    setShowSupersedeForm((prev) => !prev);
  };

  const handleSupersede = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError(null);
    if (!correctionReason.trim()) {
      setFormError(
        'A correction reason is required to preserve an auditable supersession trail.',
      );
      return;
    }

    let newObservationData: Partial<ObservationCreateInput> | undefined;
    if (createReplacement) {
      if (!replacement.raw_value.trim()) {
        setFormError('Replacement raw value is required.');
        return;
      }
      const numericValue = replacement.numeric_value.trim()
        ? Number(replacement.numeric_value)
        : null;
      const normalisedValue = replacement.normalised_value.trim()
        ? Number(replacement.normalised_value)
        : null;
      if (
        (numericValue !== null && Number.isNaN(numericValue)) ||
        (normalisedValue !== null && Number.isNaN(normalisedValue))
      ) {
        setFormError('Replacement numeric and normalised values must be numbers.');
        return;
      }
      newObservationData = {
        raw_value: replacement.raw_value.trim(),
        numeric_value: numericValue,
        normalised_value: normalisedValue,
        raw_unit: replacement.raw_unit.trim() || null,
        canonical_unit: replacement.canonical_unit.trim() || null,
        measurement_basis: replacement.measurement_basis.trim() || null,
      };
    }

    supersedeMutation.mutate({
      correction_reason: correctionReason.trim(),
      new_observation_data: newObservationData,
    });
  };

  const currentStatus = observation.observation_status;
  const canAdvance = currentStatus === 'UNVERIFIED';
  const canVerify = currentStatus === 'PENDING_REVIEW';
  const canReject =
    currentStatus === 'UNVERIFIED' || currentStatus === 'PENDING_REVIEW';
  const canReopen = currentStatus === 'REJECTED';

  return (
    <div className="rounded-lg border border-circuit-border bg-circuit-void/25">
      <div className="px-3.5 py-3">
        <div className="flex flex-wrap items-start justify-between gap-2">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h4 className="truncate text-sm font-semibold text-circuit-text">
                {observation.property_name}
              </h4>
              <Badge variant={observationStatusTone(observation.observation_status)}>
                {observationStatusLabel(observation.observation_status)}
              </Badge>
              {observation.is_superseded ? (
                <Badge variant="neutral">Superseded</Badge>
              ) : null}
            </div>
            <p className="mt-1.5 flex flex-wrap gap-x-3 gap-y-1 text-xs text-circuit-muted">
              <span>
                Raw:{' '}
                <span className="font-mono text-circuit-text">
                  {observation.raw_value}
                </span>
              </span>
              <span>
                Normalised:{' '}
                <span className="font-mono text-circuit-lime">
                  {formatMeasurement(
                    observation.normalised_value ?? observation.numeric_value,
                    observation.canonical_unit,
                  )}
                </span>
              </span>
              <span className="font-mono text-[10px] uppercase tracking-[0.1em] text-circuit-faint">
                {formatBasis(observation.measurement_basis)}
              </span>
            </p>
            <p className="mt-1 break-all font-mono text-[10px] text-circuit-faint">
              Obs {observation.id} · Evidence{' '}
              {observation.evidence_record_id ? 'linked' : 'not linked'}
              {observation.extraction_version_id ? ' · extraction linked' : ''}
            </p>
          </div>
          <span className="shrink-0 font-mono text-[10px] text-circuit-faint">
            {formatDateTime(observation.created_at)}
          </span>
        </div>

        <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-circuit-border/60 pt-3">
          {canWrite ? (
            <>
              {canAdvance ? (
                <Button
                  size="sm"
                  variant="secondary"
                  isLoading={reviewMutation.isPending}
                  onClick={() => reviewMutation.mutate(undefined)}
                >
                  <Send className="h-3.5 w-3.5" aria-hidden="true" />
                  Submit for review
                </Button>
              ) : null}
              {canVerify ? (
                <Button
                  size="sm"
                  variant="primary"
                  isLoading={reviewMutation.isPending}
                  onClick={() => reviewMutation.mutate(true)}
                >
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  Verify observation
                </Button>
              ) : null}
              {canReject ? (
                <Button
                  size="sm"
                  variant="danger"
                  isLoading={reviewMutation.isPending}
                  onClick={() => reviewMutation.mutate(false)}
                >
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                  Reject
                </Button>
              ) : null}
              {canReopen ? (
                <Button
                  size="sm"
                  variant="secondary"
                  isLoading={reviewMutation.isPending}
                  onClick={() => reviewMutation.mutate(undefined)}
                >
                  <Clock className="h-3.5 w-3.5" aria-hidden="true" />
                  Reopen for review
                </Button>
              ) : null}
              {!observation.is_superseded ? (
                <Button
                  size="sm"
                  variant="secondary"
                  onClick={openSupersedeForm}
                >
                  <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
                  {showSupersedeForm ? 'Close supersede' : 'Supersede / correct'}
                </Button>
              ) : null}
            </>
          ) : (
            <p className="text-[11px] text-circuit-faint">
              Read-only role: review actions are unavailable.
            </p>
          )}
          <Button
            size="sm"
            variant="ghost"
            onClick={() => setShowVersions((prev) => !prev)}
          >
            <History className="h-3.5 w-3.5" aria-hidden="true" />
            {showVersions ? 'Hide history' : 'Version history'}
            {showVersions ? (
              <ChevronUp className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <ChevronDown className="h-3.5 w-3.5" aria-hidden="true" />
            )}
          </Button>
        </div>

        {error ? (
          <div className="mt-3">
            <Alert variant="error">{error}</Alert>
          </div>
        ) : null}
        {success ? (
          <div className="mt-3">
            <Alert variant="success">{success}</Alert>
          </div>
        ) : null}

        {showSupersedeForm && canWrite ? (
          <form
            onSubmit={handleSupersede}
            className="mt-3 space-y-3 rounded-lg border border-circuit-amber/30 bg-circuit-amber/[0.04] p-3"
          >
            <div className="flex items-center gap-2">
              <GitBranch className="h-4 w-4 text-circuit-amber" aria-hidden="true" />
              <p className="text-xs font-semibold text-amber-100">
                Supersede observation with audit trail
              </p>
            </div>
            <p className="text-[11px] leading-relaxed text-circuit-muted">
              The original observation&apos;s values and status are preserved. An
              immutable version snapshot is written. Optionally create a corrected
              replacement observation.
            </p>
            {formError ? <Alert variant="error">{formError}</Alert> : null}
            <Textarea
              label="Correction reason"
              value={correctionReason}
              onChange={(event) => setCorrectionReason(event.target.value)}
              placeholder="Why is this observation being superseded?"
              required
            />
            <label className="flex items-start gap-2 text-xs text-circuit-muted">
              <input
                type="checkbox"
                className="mt-0.5 h-3.5 w-3.5 accent-circuit-lime"
                checked={createReplacement}
                onChange={(event) => setCreateReplacement(event.target.checked)}
              />
              <span>
                Create a corrected replacement observation linked through this version
                snapshot
              </span>
            </label>
            {createReplacement ? (
              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <Input
                  label="Replacement raw value"
                  value={replacement.raw_value}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      raw_value: event.target.value,
                    }))
                  }
                  required
                />
                <Input
                  label="Replacement raw unit"
                  value={replacement.raw_unit}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      raw_unit: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Replacement numeric value"
                  type="number"
                  step="any"
                  value={replacement.numeric_value}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      numeric_value: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Replacement normalised value"
                  type="number"
                  step="any"
                  value={replacement.normalised_value}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      normalised_value: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Replacement canonical unit"
                  value={replacement.canonical_unit}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      canonical_unit: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Replacement measurement basis"
                  value={replacement.measurement_basis}
                  onChange={(event) =>
                    setReplacement((prev) => ({
                      ...prev,
                      measurement_basis: event.target.value,
                    }))
                  }
                />
              </div>
            ) : null}
            <div className="flex flex-wrap gap-2">
              <Button
                type="submit"
                size="sm"
                variant="danger"
                isLoading={supersedeMutation.isPending}
              >
                <GitBranch className="h-3.5 w-3.5" aria-hidden="true" />
                Confirm supersession
              </Button>
              <Button
                type="button"
                size="sm"
                variant="ghost"
                onClick={() => setShowSupersedeForm(false)}
              >
                Cancel
              </Button>
            </div>
          </form>
        ) : null}

        <VersionHistoryPanel observationId={observation.id} enabled={showVersions} />
      </div>
    </div>
  );
}

export function ObservationReviewWorkflow({
  profileId,
  observations,
  onDataChanged,
}: ObservationReviewWorkflowProps) {
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });
  const [filter, setFilter] = useState<StatusFilter>('ALL');

  const counts: Record<StatusFilter, number> = {
    ALL: observations.length,
    VERIFIED: observations.filter((o) => o.observation_status === 'VERIFIED').length,
    PENDING_REVIEW: observations.filter(
      (o) => o.observation_status === 'PENDING_REVIEW',
    ).length,
    UNVERIFIED: observations.filter((o) => o.observation_status === 'UNVERIFIED')
      .length,
    REJECTED: observations.filter((o) => o.observation_status === 'REJECTED').length,
    SUPERSEDED: observations.filter((o) => o.observation_status === 'SUPERSEDED')
      .length,
  };

  const filtered =
    filter === 'ALL'
      ? observations
      : observations.filter((o) => o.observation_status === filter);

  const pendingCount = counts.UNVERIFIED + counts.PENDING_REVIEW;

  return (
    <div className="space-y-4">
      <Card className="overflow-hidden">
        <div className="border-b border-circuit-border/80 px-4 py-4 sm:px-5">
          <p className="eyebrow">Evidence governance</p>
          <h2 className="mt-1 flex items-center gap-2 text-base font-semibold tracking-tight text-circuit-text">
            <Shield className="h-4 w-4 text-circuit-emerald" aria-hidden="true" />
            Observation Review Workflow
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
            Advance observations from unverified to pending review and verified, reject
            unsuitable evidence, or supersede with a preserved audit trail.
          </p>
          <div className="mt-3 flex flex-wrap gap-2">
            <Badge variant={pendingCount > 0 ? 'amber' : 'emerald'}>
              {pendingCount} awaiting review
            </Badge>
            <Badge variant="emerald">{counts.VERIFIED} verified</Badge>
            <Badge variant={counts.REJECTED > 0 ? 'danger' : 'neutral'}>
              {counts.REJECTED} rejected
            </Badge>
            <Badge variant="neutral">{counts.SUPERSEDED} superseded</Badge>
          </div>
        </div>

        <div className="border-b border-circuit-border/80 bg-circuit-void/30 px-4 py-3 sm:px-5">
          <div className="flex flex-wrap items-center gap-1.5" role="tablist" aria-label="Filter observations by review status">
            {STATUS_FILTERS.map((item) => {
              const active = filter === item.value;
              return (
                <button
                  key={item.value}
                  type="button"
                  role="tab"
                  aria-selected={active}
                  onClick={() => setFilter(item.value)}
                  className={cn(
                    'inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40',
                    active
                      ? 'border-circuit-emerald/45 bg-circuit-emerald/[0.1] text-emerald-100'
                      : 'border-circuit-border bg-circuit-void/30 text-circuit-muted hover:border-circuit-border-strong hover:text-circuit-text',
                  )}
                >
                  {item.label}
                  <span className="font-mono text-[10px] text-circuit-faint">
                    {counts[item.value]}
                  </span>
                </button>
              );
            })}
          </div>
          {!canWrite ? (
            <p className="mt-2 text-[11px] text-circuit-faint">
              Your role has read-only access to review data.
            </p>
          ) : null}
        </div>

        <div className="space-y-3 p-3 sm:p-4">
          {observations.length === 0 ? (
            <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/25 px-4 py-10 text-center">
              <CheckCircle2
                className="mx-auto h-6 w-6 text-circuit-faint"
                aria-hidden="true"
              />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No observations to review
              </p>
              <p className="mt-1 text-xs text-circuit-muted">
                Record observations in the Property Observations tab, then return here to
                verify or correct them.
              </p>
            </div>
          ) : filtered.length === 0 ? (
            <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/25 px-4 py-8 text-center">
              <XCircle
                className="mx-auto h-5 w-5 text-circuit-faint"
                aria-hidden="true"
              />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No observations with status{' '}
                {observationStatusLabel(filter === 'ALL' ? 'VERIFIED' : filter)}
              </p>
            </div>
          ) : (
            filtered.map((observation) => (
              <ObservationReviewCard
                key={observation.id}
                observation={observation}
                canWrite={canWrite}
                onDataChanged={onDataChanged}
              />
            ))
          )}
        </div>
      </Card>

      <Card className="px-4 py-4 sm:px-5">
        <p className="eyebrow">Review lifecycle</p>
        <p className="mt-2 text-xs leading-relaxed text-circuit-muted">
          <span className="font-mono text-circuit-text">UNVERIFIED</span> →{' '}
          <span className="font-mono text-circuit-text">PENDING_REVIEW</span> →{' '}
          <span className="font-mono text-circuit-emerald">VERIFIED</span>. Rejected
          observations can be reopened for review. Verify actions record the status
          transition; supersession preserves the original raw values, evidence links and
          status while writing an immutable snapshot version. Profile scope:{' '}
          <span className="font-mono text-circuit-faint">{profileId}</span>
        </p>
      </Card>
    </div>
  );
}
