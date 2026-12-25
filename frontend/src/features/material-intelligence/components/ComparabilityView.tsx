import { useState } from 'react';
import { useMutation } from '@tanstack/react-query';
import {
  ArrowLeftRight,
  CheckCircle2,
  Info,
  Play,
  XCircle,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import type {
  CompareObservationsInput,
  ComparisonResponse,
  MaterialPropertyObservationRead,
} from '@/types/material-intelligence';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from '../api.service';
import {
  comparisonOutcomeMeta,
  dimensionCompatLabel,
  formatBasis,
  formatMeasurement,
  formatNumber,
  observationStatusLabel,
  observationStatusTone,
} from '../utils';

interface ComparabilityViewProps {
  profileId: string;
  observations: MaterialPropertyObservationRead[];
  initialObservationId?: string | null;
}

function ObservationPreview({
  label,
  observation,
}: {
  label: string;
  observation: MaterialPropertyObservationRead | undefined;
}) {
  return (
    <div className="min-w-0 rounded-lg border border-circuit-border bg-circuit-raised/35 p-3">
      <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
        {label}
      </p>
      {observation ? (
        <>
          <p className="mt-1 truncate text-sm font-medium text-circuit-text">
            {observation.property_name}
          </p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            <Badge variant={observationStatusTone(observation.observation_status)}>
              {observationStatusLabel(observation.observation_status)}
            </Badge>
            <Badge variant="neutral">
              {formatBasis(observation.measurement_basis)}
            </Badge>
            {observation.is_superseded ? (
              <Badge variant="neutral">Superseded</Badge>
            ) : null}
          </div>
          <dl className="mt-2 space-y-1 text-xs">
            <div className="flex justify-between gap-2">
              <dt className="text-circuit-faint">Raw</dt>
              <dd className="font-mono text-circuit-text">{observation.raw_value}</dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-circuit-faint">Normalised</dt>
              <dd className="font-mono text-circuit-lime">
                {formatMeasurement(
                  observation.normalised_value ?? observation.numeric_value,
                  observation.canonical_unit,
                )}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-circuit-faint">Raw unit</dt>
              <dd className="font-mono text-circuit-text">
                {observation.raw_unit || '—'}
              </dd>
            </div>
            <div className="flex justify-between gap-2">
              <dt className="text-circuit-faint">Canonical unit</dt>
              <dd className="font-mono text-circuit-text">
                {observation.canonical_unit || '—'}
              </dd>
            </div>
          </dl>
        </>
      ) : (
        <p className="mt-2 text-xs text-circuit-muted">No observation selected.</p>
      )}
    </div>
  );
}

function ResultPanel({
  result,
  observationA,
  observationB,
}: {
  result: ComparisonResponse;
  observationA: MaterialPropertyObservationRead | undefined;
  observationB: MaterialPropertyObservationRead | undefined;
}) {
  const meta = comparisonOutcomeMeta(result.result);
  const dimensionLabel = dimensionCompatLabel(result.dimension_compat);

  return (
    <div className="space-y-3">
      <div className={cn('rounded-lg border p-4', meta.accentClass)}>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2">
            {result.result === 'NOT_COMPARABLE' ? (
              <XCircle className="h-5 w-5 shrink-0" aria-hidden="true" />
            ) : (
              <CheckCircle2 className="h-5 w-5 shrink-0" aria-hidden="true" />
            )}
            <div>
              <p className="font-mono text-[10px] uppercase tracking-[0.14em] opacity-80">
                Comparability outcome
              </p>
              <h3 className="text-base font-semibold">{meta.label}</h3>
            </div>
          </div>
          <Badge variant={meta.tone}>{result.result}</Badge>
        </div>
        <div className="mt-3 rounded-md border border-current/20 bg-black/15 px-3 py-2.5">
          <p className="font-mono text-[10px] uppercase tracking-[0.12em] opacity-70">
            Explicit reason
          </p>
          <p className="mt-1 text-sm leading-relaxed">{result.reason}</p>
        </div>
        {result.notes && result.notes.length > 0 ? (
          <ul className="mt-3 space-y-1.5 text-xs leading-relaxed">
            {result.notes.map((note, index) => (
              <li key={`${index}-${note}`} className="flex gap-2">
                <span aria-hidden="true">•</span>
                <span className="min-w-0 break-words">{note}</span>
              </li>
            ))}
          </ul>
        ) : null}
      </div>

      <div className="grid gap-3 sm:grid-cols-2">
        <ObservationPreview label="Observation A" observation={observationA} />
        <ObservationPreview label="Observation B" observation={observationB} />
      </div>

      <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
        <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
          Comparability assessment details
        </h3>
        <dl className="mt-3 grid gap-x-6 gap-y-2 text-xs sm:grid-cols-2">
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Property A / B</dt>
            <dd className="break-words text-right font-mono text-circuit-text">
              {result.property_a || '—'} / {result.property_b || '—'}
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Unit A / B</dt>
            <dd className="break-words text-right font-mono text-circuit-text">
              {result.unit_a || '—'} / {result.unit_b || '—'}
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Dimension compatibility</dt>
            <dd className="text-right">
              <Badge
                variant={
                  result.dimension_compat === 'IDENTICAL'
                    ? 'emerald'
                    : result.dimension_compat === 'CONVERTIBLE'
                      ? 'cyan'
                      : result.dimension_compat === 'INCOMPATIBLE'
                        ? 'danger'
                        : 'neutral'
                }
              >
                {dimensionLabel}
              </Badge>
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Conversion factor</dt>
            <dd className="text-right font-mono text-circuit-text">
              {result.conversion_factor !== null &&
              result.conversion_factor !== undefined
                ? formatNumber(result.conversion_factor, 6)
                : 'Not required / not applicable'}
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Measurement conditions match</dt>
            <dd className="text-right">
              <Badge variant={result.conditions_match ? 'emerald' : 'amber'}>
                {result.conditions_match ? 'Yes' : 'No'}
              </Badge>
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
            <dt className="text-circuit-faint">Observation A ID</dt>
            <dd className="break-all text-right font-mono text-[10px] text-circuit-text">
              {result.observation_id_a}
            </dd>
          </div>
          <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2 sm:col-span-2">
            <dt className="text-circuit-faint">Observation B ID</dt>
            <dd className="break-all text-right font-mono text-[10px] text-circuit-text">
              {result.observation_id_b}
            </dd>
          </div>
        </dl>
      </div>
    </div>
  );
}

export function ComparabilityView({
  profileId,
  observations,
  initialObservationId,
}: ComparabilityViewProps) {
  const [obsAId, setObsAId] = useState('');
  const [obsBId, setObsBId] = useState('');
  const [allowUnitConversion, setAllowUnitConversion] = useState(true);
  const [requireSameBasis, setRequireSameBasis] = useState(true);
  const [allowDifferentConditions, setAllowDifferentConditions] = useState(false);
  const [minimumConfidence, setMinimumConfidence] = useState('0');
  const [validationError, setValidationError] = useState<string | null>(null);

  const effectiveAId =
    obsAId ||
    (initialObservationId &&
    observations.some((obs) => obs.id === initialObservationId)
      ? initialObservationId
      : '') ||
    observations[0]?.id ||
    '';
  const effectiveBId =
    obsBId ||
    (initialObservationId &&
    observations.some(
      (obs) => obs.id === initialObservationId && obs.id !== effectiveAId,
    )
      ? initialObservationId
      : '') ||
    observations.find((obs) => obs.id !== effectiveAId)?.id ||
    observations[0]?.id ||
    '';

  const observationA = observations.find((obs) => obs.id === effectiveAId);
  const observationB = observations.find((obs) => obs.id === effectiveBId);

  const compareMutation = useMutation({
    mutationFn: (payload: CompareObservationsInput) =>
      materialIntelligenceService.compareObservations(payload),
  });
  const resultObservationA = compareMutation.data
    ? observations.find((obs) => obs.id === compareMutation.data?.observation_id_a)
    : observationA;
  const resultObservationB = compareMutation.data
    ? observations.find((obs) => obs.id === compareMutation.data?.observation_id_b)
    : observationB;

  const handleCompare = () => {
    setValidationError(null);
    if (!effectiveAId || !effectiveBId) {
      setValidationError('Select two observations to compare.');
      return;
    }
    if (effectiveAId === effectiveBId) {
      setValidationError(
        'Select two different observations for a meaningful comparability assessment.',
      );
      return;
    }
    const parsedMinConfidence = Number(minimumConfidence || '0');
    if (Number.isNaN(parsedMinConfidence) || parsedMinConfidence < 0) {
      setValidationError('Minimum confidence must be a non-negative number.');
      return;
    }
    compareMutation.mutate({
      obs_a_id: effectiveAId,
      obs_b_id: effectiveBId,
      allow_unit_conversion: allowUnitConversion,
      require_same_basis: requireSameBasis,
      allow_different_conditions: allowDifferentConditions,
      minimum_confidence: parsedMinConfidence,
    });
  };

  return (
    <div className="space-y-4">
      <Card className="overflow-hidden">
        <div className="border-b border-circuit-border/80 px-4 py-4 sm:px-5">
          <p className="eyebrow">Property comparability</p>
          <h2 className="mt-1 flex items-center gap-2 text-base font-semibold tracking-tight text-circuit-text">
            <ArrowLeftRight className="h-4 w-4 text-circuit-lime" aria-hidden="true" />
            Comparability View
          </h2>
          <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
            Assess whether two scientific property observations can be compared directly,
            after unit conversion, only conditionally, or not at all — with explicit
            reasons.
          </p>
        </div>

        <div className="space-y-4 px-4 py-4 sm:px-5">
          {observations.length < 2 ? (
            <Alert variant="info" title="Two observations are required">
              This profile has {observations.length} observation
              {observations.length === 1 ? '' : 's'}. Add at least two observations in the
              Property Observations tab to compare scientific values and conditions.
            </Alert>
          ) : null}

          <div className="grid gap-3 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="compare-obs-a" className="field-label">
                Observation A
              </label>
              <select
                id="compare-obs-a"
                className="field-input"
                value={effectiveAId}
                onChange={(event) => setObsAId(event.target.value)}
              >
                {observations.length === 0 ? (
                  <option value="">No observations</option>
                ) : null}
                {observations.map((obs) => (
                  <option key={obs.id} value={obs.id}>
                    {obs.property_name} · {obs.raw_value}
                    {obs.raw_unit ? ` ${obs.raw_unit}` : ''} ·{' '}
                    {observationStatusLabel(obs.observation_status)}
                    {obs.is_superseded ? ' · Superseded' : ''}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="compare-obs-b" className="field-label">
                Observation B
              </label>
              <select
                id="compare-obs-b"
                className="field-input"
                value={effectiveBId}
                onChange={(event) => setObsBId(event.target.value)}
              >
                {observations.length === 0 ? (
                  <option value="">No observations</option>
                ) : null}
                {observations.map((obs) => (
                  <option key={obs.id} value={obs.id}>
                    {obs.property_name} · {obs.raw_value}
                    {obs.raw_unit ? ` ${obs.raw_unit}` : ''} ·{' '}
                    {observationStatusLabel(obs.observation_status)}
                    {obs.is_superseded ? ' · Superseded' : ''}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <ObservationPreview label="Observation A preview" observation={observationA} />
            <ObservationPreview label="Observation B preview" observation={observationB} />
          </div>

          <div className="rounded-lg border border-circuit-border bg-circuit-void/30 p-3.5">
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
              Comparison options
            </p>
            <div className="mt-3 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <label className="flex items-start gap-2 text-xs leading-relaxed text-circuit-muted">
                <input
                  type="checkbox"
                  className="mt-0.5 h-3.5 w-3.5 accent-circuit-lime"
                  checked={allowUnitConversion}
                  onChange={(event) => setAllowUnitConversion(event.target.checked)}
                />
                <span>
                  Allow unit conversion
                  <span className="block text-[10px] text-circuit-faint">
                    Convert compatible units before comparing.
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-2 text-xs leading-relaxed text-circuit-muted">
                <input
                  type="checkbox"
                  className="mt-0.5 h-3.5 w-3.5 accent-circuit-lime"
                  checked={requireSameBasis}
                  onChange={(event) => setRequireSameBasis(event.target.checked)}
                />
                <span>
                  Require same measurement basis
                  <span className="block text-[10px] text-circuit-faint">
                    Different dry/wet basis becomes conditional.
                  </span>
                </span>
              </label>
              <label className="flex items-start gap-2 text-xs leading-relaxed text-circuit-muted">
                <input
                  type="checkbox"
                  className="mt-0.5 h-3.5 w-3.5 accent-circuit-lime"
                  checked={allowDifferentConditions}
                  onChange={(event) =>
                    setAllowDifferentConditions(event.target.checked)
                  }
                />
                <span>
                  Allow different conditions
                  <span className="block text-[10px] text-circuit-faint">
                    Treat differing test conditions as acceptable.
                  </span>
                </span>
              </label>
              <Input
                label="Minimum confidence"
                type="number"
                min="0"
                step="0.01"
                value={minimumConfidence}
                onChange={(event) => setMinimumConfidence(event.target.value)}
                hint="0 means no confidence threshold."
              />
            </div>
          </div>

          {validationError ? <Alert variant="error">{validationError}</Alert> : null}
          {compareMutation.error ? (
            <Alert variant="error" title="Comparability assessment failed">
              {getApiError(compareMutation.error).message}
            </Alert>
          ) : null}

          <div className="flex flex-wrap items-center gap-2">
            <Button
              onClick={handleCompare}
              isLoading={compareMutation.isPending}
              disabled={observations.length === 0}
            >
              <Play className="h-3.5 w-3.5" aria-hidden="true" />
              Run comparability assessment
            </Button>
            {compareMutation.data ? (
              <Button
                variant="ghost"
                size="sm"
                onClick={() => {
                  setObsAId('');
                  setObsBId('');
                  setValidationError(null);
                  compareMutation.reset();
                }}
              >
                Clear result
              </Button>
            ) : null}
            <span className="inline-flex items-center gap-1.5 text-[11px] text-circuit-faint">
              <Info className="h-3.5 w-3.5" aria-hidden="true" />
              Profile scope: <span className="font-mono">{profileId}</span>
            </span>
          </div>

          {compareMutation.data ? (
            <ResultPanel
              result={compareMutation.data}
              observationA={resultObservationA}
              observationB={resultObservationB}
            />
          ) : (
            <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/20 px-4 py-8 text-center">
              <ArrowLeftRight
                className="mx-auto h-5 w-5 text-circuit-faint"
                aria-hidden="true"
              />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No comparability assessment run yet
              </p>
              <p className="mt-1 text-xs text-circuit-muted">
                Select two observations and run the assessment to see outcomes, dimension
                compatibility, conversion factors and explicit reasons.
              </p>
            </div>
          )}
        </div>
      </Card>
    </div>
  );
}
