import type {
  ComparisonResponse,
  ComparabilityOutcome,
  ObservationStatus,
  ProfileStatus,
  ProfileType,
  ProfileStatistics,
} from '@/types/material-intelligence';

export type BadgeTone =
  | 'neutral'
  | 'emerald'
  | 'lime'
  | 'cyan'
  | 'amber'
  | 'danger';

export const PROFILE_TYPE_LABELS: Record<ProfileType, string> = {
  GLOBAL_REFERENCE: 'Global Reference',
  ORGANISATION: 'Organisation',
  FACILITY: 'Facility',
  BATCH: 'Batch',
  HISTORICAL: 'Historical',
};

export const PROFILE_STATUS_LABELS: Record<ProfileStatus, string> = {
  ACTIVE: 'Active',
  ARCHIVED: 'Archived',
  SUPERSEDED: 'Superseded',
};

export const OBSERVATION_STATUS_LABELS: Record<ObservationStatus, string> = {
  VERIFIED: 'Verified',
  UNVERIFIED: 'Unverified',
  PENDING_REVIEW: 'Pending review',
  REJECTED: 'Rejected',
  SUPERSEDED: 'Superseded',
};

export function profileTypeLabel(value: string): string {
  return PROFILE_TYPE_LABELS[value as ProfileType] ?? value;
}

export function profileStatusTone(status: string): BadgeTone {
  if (status === 'ACTIVE') return 'emerald';
  if (status === 'ARCHIVED') return 'amber';
  if (status === 'SUPERSEDED') return 'neutral';
  return 'neutral';
}

export function observationStatusTone(status: string): BadgeTone {
  switch (status) {
    case 'VERIFIED':
      return 'emerald';
    case 'PENDING_REVIEW':
      return 'cyan';
    case 'UNVERIFIED':
      return 'amber';
    case 'REJECTED':
      return 'danger';
    case 'SUPERSEDED':
      return 'neutral';
    default:
      return 'neutral';
  }
}

export function observationStatusLabel(status: string): string {
  return (
    OBSERVATION_STATUS_LABELS[status as ObservationStatus] ??
    status.replace(/_/g, ' ')
  );
}

export interface OutcomeMeta {
  label: string;
  tone: BadgeTone;
  accentClass: string;
}

export const COMPARISON_OUTCOME_META: Record<ComparabilityOutcome, OutcomeMeta> = {
  DIRECTLY_COMPARABLE: {
    label: 'Directly comparable',
    tone: 'emerald',
    accentClass: 'border-circuit-emerald/35 bg-circuit-emerald/[0.07] text-emerald-200',
  },
  COMPARABLE_AFTER_CONVERSION: {
    label: 'Comparable after conversion',
    tone: 'cyan',
    accentClass: 'border-circuit-cyan/35 bg-circuit-cyan/[0.07] text-cyan-100',
  },
  CONDITIONALLY_COMPARABLE: {
    label: 'Conditionally comparable',
    tone: 'amber',
    accentClass: 'border-circuit-amber/35 bg-circuit-amber/[0.08] text-amber-100',
  },
  NOT_COMPARABLE: {
    label: 'Not comparable',
    tone: 'danger',
    accentClass: 'border-circuit-danger/35 bg-circuit-danger/[0.08] text-red-200',
  },
  INSUFFICIENT_INFORMATION: {
    label: 'Insufficient information',
    tone: 'neutral',
    accentClass: 'border-circuit-border-strong bg-circuit-raised/60 text-circuit-muted',
  },
};

export function comparisonOutcomeMeta(
  outcome: ComparisonResponse['result'],
): OutcomeMeta {
  return (
    COMPARISON_OUTCOME_META[outcome] ?? {
      label: outcome.replace(/_/g, ' '),
      tone: 'neutral',
      accentClass: 'border-circuit-border-strong bg-circuit-raised/60 text-circuit-muted',
    }
  );
}

export const DIMENSION_COMPAT_LABELS: Record<string, string> = {
  IDENTICAL: 'Identical',
  CONVERTIBLE: 'Convertible',
  INCOMPATIBLE: 'Incompatible',
  UNKNOWN: 'Unknown',
};

export function dimensionCompatLabel(value: string): string {
  return DIMENSION_COMPAT_LABELS[value] ?? value.replace(/_/g, ' ');
}

export function formatDateTime(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString();
}

export function formatDate(value: string | null | undefined): string {
  if (!value) return '—';
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleDateString();
}

export function formatNumber(
  value: number | null | undefined,
  digits = 4,
): string {
  if (value === null || value === undefined || Number.isNaN(value)) return '—';
  return Number(value.toFixed(digits)).toString();
}

export function formatMeasurement(
  value: number | null | undefined,
  unit: string | null | undefined,
): string {
  if (value === null || value === undefined) return '—';
  const formatted = formatNumber(value);
  return unit ? `${formatted} ${unit}` : formatted;
}

export function formatTimeWindow(window: ProfileStatistics['time_window']): string {
  if (!window) return 'No time window applied';
  if (typeof window === 'string') return window;
  if (!window.start && !window.end) return 'All time (no date bounds applied)';
  const start = window.start ? formatDateTime(window.start) : 'Earliest available';
  const end = window.end ? formatDateTime(window.end) : 'Present';
  return `${start} → ${end}`;
}

export function formatBasis(value: string | null | undefined): string {
  if (!value) return 'Not specified';
  return value.replace(/_/g, ' ');
}
