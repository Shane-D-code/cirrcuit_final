import { useState, type FormEvent } from 'react';
import { useQuery } from '@tanstack/react-query';
import {
  AlertTriangle,
  BarChart3,
  CheckCircle2,
  Circle,
  Filter,
  RefreshCw,
  RotateCcw,
  Sigma,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import type { ProfileStatisticsParams } from '@/types/material-intelligence';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from '../api.service';
import { formatBasis, formatNumber, formatTimeWindow } from '../utils';

interface VariabilityAnalysisProps {
  profileId: string;
}

interface FilterFormState {
  status_filter: string;
  measurement_basis: string;
  facility_reference: string;
  start_date: string;
  end_date: string;
}

const DEFAULT_FILTERS: FilterFormState = {
  status_filter: 'VERIFIED',
  measurement_basis: '',
  facility_reference: '',
  start_date: '',
  end_date: '',
};

const STATUS_OPTIONS = [
  'VERIFIED',
  'PENDING_REVIEW',
  'UNVERIFIED',
  'REJECTED',
  'SUPERSEDED',
];

const DIMENSION_LABELS: Record<string, string> = {
  chemical_composition: 'Chemical composition',
  physical_properties: 'Physical properties',
  functional_properties: 'Functional properties',
  operational_characteristics: 'Operational characteristics',
  measurement_methods: 'Measurement methods',
  provenance: 'Provenance',
  measurement_conditions: 'Measurement conditions',
};

function readableReason(reason: string | null | undefined): string {
  if (!reason) return '';
  return reason.replace(/_/g, ' ');
}

function StatTile({
  label,
  value,
  unit,
  hint,
  accent,
}: {
  label: string;
  value: string;
  unit?: string | null;
  hint?: string;
  accent?: boolean;
}) {
  return (
    <div
      className={cn(
        'min-w-0 rounded-lg border px-3.5 py-3',
        accent
          ? 'border-circuit-sage/35 bg-circuit-sage-light'
          : 'border-circuit-border bg-circuit-void/30',
      )}
    >
      <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
        {label}
      </p>
      <p className="mt-1 break-words font-mono text-lg font-semibold text-circuit-text">
        {value}
        {unit ? (
          <span className="ml-1 text-xs font-normal text-circuit-muted">{unit}</span>
        ) : null}
      </p>
      {hint ? <p className="mt-1 text-[10px] leading-snug text-circuit-faint">{hint}</p> : null}
    </div>
  );
}

export function VariabilityAnalysis({ profileId }: VariabilityAnalysisProps) {
  const [form, setForm] = useState<FilterFormState>(DEFAULT_FILTERS);
  const [applied, setApplied] = useState<FilterFormState>(DEFAULT_FILTERS);

  const params: ProfileStatisticsParams = {
    status_filter: applied.status_filter || undefined,
    measurement_basis: applied.measurement_basis || undefined,
    facility_reference: applied.facility_reference.trim() || undefined,
    start_date: applied.start_date || undefined,
    end_date: applied.end_date || undefined,
  };

  const statsQuery = useQuery({
    queryKey: ['material-intelligence', 'statistics', profileId, params],
    queryFn: () => materialIntelligenceService.getStatistics(profileId, params),
  });

  const completenessQuery = useQuery({
    queryKey: ['material-intelligence', 'completeness', profileId],
    queryFn: () => materialIntelligenceService.getCompleteness(profileId),
  });

  const handleApply = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setApplied({ ...form });
  };

  const handleReset = () => {
    setForm(DEFAULT_FILTERS);
    setApplied(DEFAULT_FILTERS);
  };

  const stats = statsQuery.data;
  const completeness = completenessQuery.data;
  const exclusionReasons = stats?.exclusion_reasons?.length
    ? stats.exclusion_reasons
    : stats?.sample_exclusion_reason
      ? [stats.sample_exclusion_reason]
      : [];
  const propertyNames =
    stats?.properties && stats.properties.length > 0
      ? stats.properties
      : stats?.property
        ? [stats.property]
        : [];
  const unitNames =
    stats?.units && stats.units.length > 0
      ? stats.units
      : stats?.unit
        ? [stats.unit]
        : [];
  const unit = unitNames.length === 1 ? unitNames[0] : null;
  const mixedQuantities = propertyNames.length > 1 || unitNames.length > 1;

  const completenessPercent = completeness
    ? Math.min(
        100,
        Math.round(
          (completeness.completeness_score / (completeness.max_score || 100)) * 100,
        ),
      )
    : 0;

  return (
    <div className="space-y-4">
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
          <div className="min-w-0">
            <p className="eyebrow">Variability & data quality</p>
            <h2 className="mt-1 flex items-center gap-2 text-base font-semibold tracking-tight text-circuit-text">
              <BarChart3 className="h-4 w-4 text-circuit-cyan" aria-hidden="true" />
              Variability Analysis
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
              Descriptive statistics with explicit sample counts, filters and exclusions.
            </p>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void statsQuery.refetch()}
            disabled={statsQuery.isFetching}
          >
            <RefreshCw
              className={cn('h-3.5 w-3.5', statsQuery.isFetching && 'animate-spin')}
              aria-hidden="true"
            />
            Refresh
          </Button>
        </div>

        <form
          onSubmit={handleApply}
          className="space-y-3 border-b border-circuit-border/80 bg-circuit-void/30 px-4 py-4 sm:px-5"
        >
          <div className="flex items-center gap-2">
            <Filter className="h-3.5 w-3.5 text-circuit-faint" aria-hidden="true" />
            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
              Statistical inclusion filters
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            <div className="space-y-1.5">
              <label htmlFor="stats-status" className="field-label">
                Observation status
              </label>
              <select
                id="stats-status"
                className="field-input"
                value={form.status_filter}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    status_filter: event.target.value,
                  }))
                }
              >
                {STATUS_OPTIONS.map((status) => (
                  <option key={status} value={status}>
                    {status.replace(/_/g, ' ')}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="stats-basis" className="field-label">
                Measurement basis
              </label>
              <select
                id="stats-basis"
                className="field-input"
                value={form.measurement_basis}
                onChange={(event) =>
                  setForm((prev) => ({
                    ...prev,
                    measurement_basis: event.target.value,
                  }))
                }
              >
                <option value="">Any basis</option>
                <option value="dry">Dry</option>
                <option value="wet">Wet</option>
                <option value="as-received">As received</option>
                <option value="other">Other</option>
              </select>
            </div>
            <Input
              label="Facility reference"
              value={form.facility_reference}
              onChange={(event) =>
                setForm((prev) => ({
                  ...prev,
                  facility_reference: event.target.value,
                }))
              }
              placeholder="e.g. Plant #3"
            />
            <Input
              label="Measured from"
              type="date"
              value={form.start_date}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, start_date: event.target.value }))
              }
            />
            <Input
              label="Measured to"
              type="date"
              value={form.end_date}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, end_date: event.target.value }))
              }
            />
            <div className="flex items-end gap-2">
              <Button type="submit" size="sm">
                <Filter className="h-3.5 w-3.5" aria-hidden="true" />
                Apply filters
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={handleReset}>
                <RotateCcw className="h-3.5 w-3.5" aria-hidden="true" />
                Reset
              </Button>
            </div>
          </div>
        </form>

        <div className="space-y-4 px-4 py-4 sm:px-5">
          {statsQuery.isLoading ? (
            <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4" aria-label="Loading statistics">
              {[0, 1, 2, 3, 4, 5, 6, 7].map((index) => (
                <div
                  key={index}
                  className="h-20 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40"
                />
              ))}
            </div>
          ) : statsQuery.error ? (
            <Alert variant="error" title="Unable to load variability statistics">
              {getApiError(statsQuery.error).message}
            </Alert>
          ) : stats ? (
            <>
              <div className="flex flex-wrap items-center gap-1.5">
                {propertyNames.length > 0 ? (
                  propertyNames.map((name) => (
                    <Badge key={name} variant="cyan">
                      {name}
                    </Badge>
                  ))
                ) : (
                  <Badge variant="neutral">No property selected</Badge>
                )}
                {unitNames.length > 0 ? (
                  unitNames.map((unitName) => (
                    <Badge key={unitName} variant="neutral">
                      {unitName}
                    </Badge>
                  ))
                ) : (
                  <Badge variant="neutral">No unit</Badge>
                )}
                <Badge variant="neutral">
                  Basis: {formatBasis(stats.measurement_basis)}
                </Badge>
              </div>

              {mixedQuantities ? (
                <Alert variant="info" title="Multiple properties or units included">
                  This statistic combines{' '}
                  {propertyNames.length > 1
                    ? `${propertyNames.length} properties (${propertyNames.join(', ')})`
                    : 'one property'}{' '}
                  and{' '}
                  {unitNames.length > 1
                    ? `${unitNames.length} units (${unitNames.join(', ')})`
                    : unitNames.length === 1
                      ? `unit ${unitNames[0]}`
                      : 'unspecified units'}
                  . Interpret summary moments cautiously; narrow the measurement basis,
                  facility or time window so included observations describe comparable
                  quantities.
                </Alert>
              ) : null}

              {stats.observation_count === 0 ? (
                <Alert variant="warning" title="No observations included in the statistic">
                  {exclusionReasons.length > 0
                    ? `Explicit reason: ${exclusionReasons.map(readableReason).join('; ')}.`
                    : 'No numeric observations matched the selected filters.'}{' '}
                  {stats.excluded_count > 0
                    ? `${stats.excluded_count} observation${stats.excluded_count === 1 ? '' : 's'} excluded by the applied filters.`
                    : 'Only numeric observations with a valid status and basis are eligible.'}
                </Alert>
              ) : (
                <>
                  {stats.excluded_count > 0 ? (
                    <Alert variant="warning" title="Statistical exclusions disclosed">
                      {stats.excluded_count} observation
                      {stats.excluded_count === 1 ? ' was' : 's were'} excluded from
                      the statistic.{' '}
                      {exclusionReasons.length > 0
                        ? `Reason${exclusionReasons.length === 1 ? '' : 's'}: ${exclusionReasons.map(readableReason).join('; ')}.`
                        : 'Filtered out by status, basis, facility or date bounds.'}
                    </Alert>
                  ) : null}

                  {stats.insufficient_statistics &&
                  stats.insufficient_statistics.length > 0 ? (
                    <Alert variant="info" title="Insufficient sample count disclosed">
                      n = {stats.observation_count}. Omitted statistics:{' '}
                      {stats.insufficient_statistics.join(', ')}. Minimum
                      requirements: mean/median n ≥ 2, standard deviation n ≥ 3,
                      IQR n ≥ 4, percentiles n ≥ 5. No values are fabricated for
                      insufficient samples.
                    </Alert>
                  ) : null}

                  <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                    <StatTile
                      label="Observations included"
                      value={String(stats.observation_count)}
                      hint={`Count (legacy) = ${stats.count}`}
                      accent
                    />
                    <StatTile
                      label="Excluded observations"
                      value={String(stats.excluded_count)}
                      hint={
                        exclusionReasons.length > 0
                          ? readableReason(exclusionReasons[0])
                          : 'No exclusions'
                      }
                    />
                    <StatTile
                      label="Mean"
                      value={formatNumber(stats.mean)}
                      unit={unit}
                      hint={
                        stats.mean === null
                          ? 'Requires at least 2 observations'
                          : 'Arithmetic mean'
                      }
                    />
                    <StatTile
                      label="Median"
                      value={formatNumber(stats.median)}
                      unit={unit}
                      hint={
                        stats.median === null
                          ? 'Requires at least 2 observations'
                          : '50th percentile (p50)'
                      }
                    />
                    <StatTile
                      label="Standard deviation"
                      value={formatNumber(stats.std_dev)}
                      unit={unit}
                      hint={
                        stats.std_dev === null
                          ? 'Requires at least 3 observations'
                          : 'Sample standard deviation (n − 1)'
                      }
                    />
                    <StatTile
                      label="Interquartile range"
                      value={formatNumber(stats.iqr)}
                      unit={unit}
                      hint={
                        stats.iqr === null
                          ? 'Requires at least 4 observations'
                          : 'p75 − p25'
                      }
                    />
                    <StatTile
                      label="Minimum"
                      value={formatNumber(stats.min)}
                      unit={unit}
                    />
                    <StatTile
                      label="Maximum"
                      value={formatNumber(stats.max)}
                      unit={unit}
                    />
                  </div>

                  {Object.keys(stats.percentiles ?? {}).length > 0 ? (
                    <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
                      <div className="flex items-center gap-2">
                        <Sigma className="h-4 w-4 text-circuit-sage-dark" aria-hidden="true" />
                        <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
                          Percentile distribution
                        </h3>
                      </div>
                      <dl className="mt-3 grid grid-cols-2 gap-3 sm:grid-cols-5">
                        {Object.entries(stats.percentiles).map(([key, value]) => (
                          <div key={key} className="min-w-0">
                            <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                              p{key}
                            </dt>
                            <dd className="mt-0.5 break-words font-mono text-sm text-circuit-text">
                              {formatNumber(value)}
                              {value !== null && unit ? (
                                <span className="ml-1 text-[10px] text-circuit-muted">
                                  {unit}
                                </span>
                              ) : null}
                            </dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  ) : null}
                </>
              )}

              {stats.q1 !== null && stats.q3 !== null && stats.iqr !== null && stats.observation_count !== 0 ? (
                <div className="rounded-lg border border-circuit-amber/30 bg-circuit-amber/[0.04] p-3.5">
                  <div className="flex items-center gap-2">
                    <AlertTriangle className="h-4 w-4 text-circuit-amber" aria-hidden="true" />
                    <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-amber">
                      Outlier bounds (IQR method)
                    </h3>
                  </div>
                  <p className="mt-1 text-[10px] leading-relaxed text-circuit-text">
                    Values below <span className="font-mono text-circuit-text">{formatNumber(stats.q1! - 1.5 * stats.iqr!)}</span> or above <span className="font-mono text-circuit-text">{formatNumber(stats.q3! + 1.5 * stats.iqr!)}</span> are flagged as potential outliers. Anomaly flags do not imply invalid observations — review context before acting.
                  </p>
                  <div className="mt-2 grid gap-3 sm:grid-cols-4">
                    <StatTile
                      label="Q1 (25th percentile)"
                      value={formatNumber(stats.q1)}
                      unit={unit}
                    />
                    <StatTile
                      label="Q3 (75th percentile)"
                      value={formatNumber(stats.q3)}
                      unit={unit}
                    />
                    <StatTile
                      label="Lower outlier bound"
                      value={formatNumber(stats.q1! - 1.5 * stats.iqr!)}
                      unit={unit}
                    />
                    <StatTile
                      label="Upper outlier bound"
                      value={formatNumber(stats.q3! + 1.5 * stats.iqr!)}
                      unit={unit}
                    />
                  </div>
                  <p className="mt-2 text-[10px] leading-relaxed text-circuit-muted">
                    Outlier detection uses the interquartile range (IQR) method: values
                    outside [Q1 − 1.5×IQR, Q3 + 1.5×IQR] are potential anomalies. This is
                    a statistical flag, not a determination of invalidity — no observation
                    is automatically rejected or modified based on outlier status alone.
                  </p>
                </div>
              ) : null}

              <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
                <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
                  Statistical basis & disclosures
                </h3>
                <dl className="mt-3 grid gap-x-6 gap-y-2 text-xs sm:grid-cols-2">
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Statistical method</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {stats.statistical_method_detail || stats.statistical_method}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Time window</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {formatTimeWindow(stats.time_window)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Status filter</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {stats.applicable_filters?.status || 'VERIFIED'}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Basis filter</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {formatBasis(stats.applicable_filters?.measurement_basis)}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Facility filter</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {stats.applicable_filters?.facility_reference || 'None'}
                    </dd>
                  </div>
                  <div className="flex items-start justify-between gap-3 border-b border-circuit-border/50 pb-2">
                    <dt className="text-circuit-faint">Exclusion reasons</dt>
                    <dd className="text-right font-mono text-circuit-text">
                      {exclusionReasons.length > 0
                        ? exclusionReasons.map(readableReason).join(', ')
                        : 'None'}
                    </dd>
                  </div>
                </dl>
              </div>
            </>
          ) : null}
        </div>
      </Card>

      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
          <div className="min-w-0">
            <p className="eyebrow">Scientific completeness</p>
            <h2 className="mt-1 text-base font-semibold tracking-tight text-circuit-text">
              Completeness Assessment
            </h2>
            <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
              Seven-dimension scientific coverage indicator for this profile.
            </p>
          </div>
          <Button
            size="sm"
            variant="secondary"
            onClick={() => void completenessQuery.refetch()}
            disabled={completenessQuery.isFetching}
          >
            <RefreshCw
              className={cn(
                'h-3.5 w-3.5',
                completenessQuery.isFetching && 'animate-spin',
              )}
              aria-hidden="true"
            />
            Refresh
          </Button>
        </div>

        <div className="space-y-4 px-4 py-4 sm:px-5">
          {completenessQuery.isLoading ? (
            <div className="space-y-3" aria-label="Loading completeness assessment">
              <div className="h-16 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40" />
              <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                {[0, 1, 2, 3, 4, 5, 6].map((index) => (
                  <div
                    key={index}
                    className="h-10 animate-pulse rounded-lg border border-circuit-border bg-circuit-raised/40"
                  />
                ))}
              </div>
            </div>
          ) : completenessQuery.error ? (
            <Alert variant="error" title="Unable to load completeness assessment">
              {getApiError(completenessQuery.error).message}
            </Alert>
          ) : completeness ? (
            <>
              <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
                <div className="flex flex-wrap items-end justify-between gap-3">
                  <div>
                    <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                      Completeness score
                    </p>
                    <p className="mt-1 font-mono text-2xl font-semibold text-circuit-sage-dark">
                      {completeness.completeness_score}
                      <span className="ml-1 text-sm font-normal text-circuit-muted">
                        / {completeness.max_score}
                      </span>
                    </p>
                  </div>
                  <Badge variant={completenessPercent >= 75 ? 'emerald' : 'amber'}>
                    {completenessPercent}% covered
                  </Badge>
                </div>
                <div
                  className="mt-3 h-2 overflow-hidden rounded-full border border-circuit-border bg-circuit-void"
                  role="progressbar"
                  aria-label="Completeness score"
                  aria-valuemin={0}
                  aria-valuemax={100}
                  aria-valuenow={completenessPercent}
                >
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-circuit-sage to-circuit-amber transition-[width]"
                    style={{ width: `${completenessPercent}%` }}
                  />
                </div>
                <p className="mt-2 text-[11px] leading-relaxed text-circuit-faint">
                  Completeness reflects evidence coverage and verification; it is not a
                  certification of scientific quality.
                </p>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <StatTile
                  label="Total observations"
                  value={String(completeness.total_observations)}
                />
                <StatTile
                  label="Verified observations"
                  value={String(completeness.verified_observations)}
                  hint={`${completeness.verification_rate}% verification rate`}
                />
                <StatTile
                  label="With evidence linkage"
                  value={String(completeness.observations_with_evidence_linkage)}
                  hint={`${completeness.observations_with_extraction_version ?? 0} with extraction version`}
                />
                <StatTile
                  label="With measurement conditions"
                  value={String(completeness.observations_with_measurement_conditions)}
                />
              </div>

              <div>
                <h3 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
                  Coverage dimensions
                </h3>
                <div className="mt-2 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                  {Object.entries(DIMENSION_LABELS).map(([key, label]) => {
                    const satisfied = Boolean(
                      completeness.dimensions[
                        key as keyof typeof completeness.dimensions
                      ],
                    );
                    return (
                      <div
                        key={key}
                        className={cn(
                          'flex items-center gap-2 rounded-lg border px-3 py-2 text-xs',
                          satisfied
                            ? 'border-circuit-sage/30 bg-circuit-sage-light text-circuit-sage-dark'
                            : 'border-circuit-border bg-circuit-void/25 text-circuit-muted',
                        )}
                      >
                        {satisfied ? (
                          <CheckCircle2
                            className="h-4 w-4 shrink-0 text-circuit-sage-dark"
                            aria-hidden="true"
                          />
                        ) : (
                          <Circle
                            className="h-4 w-4 shrink-0 text-circuit-faint"
                            aria-hidden="true"
                          />
                        )}
                        <span className="min-w-0 flex-1">{label}</span>
                        <span className="font-mono text-[9px] uppercase tracking-[0.1em] text-circuit-faint">
                          {satisfied ? 'covered' : 'missing'}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>

              {completeness.completeness_score === 0 ? (
                <Alert variant="info" title="Completeness not yet established">
                  <AlertTriangle className="mr-1 inline h-3.5 w-3.5" aria-hidden="true" />
                  Add verified observations with conditions and provenance to raise the
                  completeness assessment.
                </Alert>
              ) : null}
            </>
          ) : null}
        </div>
      </Card>
    </div>
  );
}
