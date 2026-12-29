import {
  AlertTriangle,
  CheckCircle2,
  Clock,
  HelpCircle,
  Loader2,
  MinusCircle,
  XCircle,
} from 'lucide-react';
import { cn } from '@/utils/cn';

interface StatusBadgeProps {
  status: string;
  variant?: 'auto' | 'sage' | 'dusty-blue' | 'neutral' | 'warning' | 'error' | 'muted';
  showIcon?: boolean;
  className?: string;
}

const STATUS_VARIANTS: Record<string, Exclude<StatusBadgeProps['variant'], 'auto' | undefined>> = {
  completed: 'sage',
  verified: 'sage',
  active: 'sage',
  satisfied: 'sage',
  published: 'sage',
  generated: 'sage',
  approved: 'sage',
  pending: 'dusty-blue',
  processing: 'dusty-blue',
  queued: 'dusty-blue',
  running: 'dusty-blue',
  under_review: 'warning',
  'under-review': 'warning',
  pending_review: 'warning',
  requires_technical_review: 'warning',
  requires_review: 'warning',
  partially_satisfied: 'warning',
  partial: 'warning',
  draft: 'neutral',
  unverified: 'neutral',
  evidence_missing: 'neutral',
  failed: 'error',
  rejected: 'error',
  error: 'error',
  not_satisfied: 'error',
  cancelled: 'muted',
  withdrawn: 'muted',
  superseded: 'muted',
  archived: 'muted',
  unknown: 'muted',
};

const VARIANT_CLASSES: Record<
  Exclude<StatusBadgeProps['variant'], 'auto' | undefined>,
  string
> = {
  sage: 'border-circuit-sage/40 bg-circuit-sage/10 text-circuit-sage-dark',
  'dusty-blue': 'border-circuit-dusty-blue/60 bg-circuit-dusty-blue/20 text-circuit-dusty-blue-dark',
  neutral: 'border-circuit-border bg-circuit-surface text-circuit-muted',
  warning: 'border-circuit-warning/40 bg-circuit-warning/10 text-circuit-warning',
  error: 'border-circuit-error/40 bg-circuit-error/10 text-circuit-error',
  muted: 'border-circuit-border bg-circuit-surface text-circuit-muted',
};

function getStatusIcon(variant: Exclude<StatusBadgeProps['variant'], 'auto' | undefined>, raw: string) {
  const key = raw.toLowerCase();
  if (key === 'processing' || key === 'running') {
    return Loader2;
  }
  switch (variant) {
    case 'sage':
      return CheckCircle2;
    case 'error':
      return XCircle;
    case 'warning':
      return AlertTriangle;
    case 'dusty-blue':
      return Clock;
    case 'muted':
      return MinusCircle;
    case 'neutral':
    default:
      return HelpCircle;
  }
}

export function StatusBadge({
  status,
  variant = 'auto',
  showIcon = true,
  className,
}: StatusBadgeProps) {
  const resolved: Exclude<StatusBadgeProps['variant'], 'auto' | undefined> =
    variant === 'auto'
      ? (STATUS_VARIANTS[status.toLowerCase()] ?? 'neutral')
      : variant;

  const label = status
    .split(/_|-|\s/)
    .filter(Boolean)
    .map((part) => part.charAt(0).toUpperCase() + part.slice(1).toLowerCase())
    .join(' ');

  const Icon = getStatusIcon(resolved, status);
  const isSpinning = status.toLowerCase() === 'processing' || status.toLowerCase() === 'running';

  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.14em]',
        VARIANT_CLASSES[resolved],
        className,
      )}
    >
      {showIcon ? (
        <Icon
          className={cn('h-3 w-3 shrink-0', isSpinning && 'animate-spin')}
          aria-hidden="true"
        />
      ) : null}
      <span>{label}</span>
    </span>
  );
}
