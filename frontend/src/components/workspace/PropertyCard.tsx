import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { cn } from '@/utils/cn';

interface PropertyCardProps {
  name: string;
  value: string | number | null;
  unit?: string | null;
  basis?: string | null;
  method?: string | null;
  sample?: string | null;
  validationStatus?: string | null;
  evidenceReference?: string | null;
  className?: string;
}

const VALIDATION_LABELS: Record<string, string> = {
  valid: 'Valid',
  invalid: 'Invalid',
  rejected: 'Rejected',
  requires_review: 'Requires Review',
  pending_review: 'Pending Review',
};

export function PropertyCard({
  name,
  value,
  unit,
  basis,
  method,
  sample,
  validationStatus,
  evidenceReference,
  className,
}: PropertyCardProps) {
  return (
    <Card className={cn('p-5', className)}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
            Property
          </p>
          <p className="mt-0.5 text-sm font-medium text-circuit-text">{name}</p>
          <div className="mt-2 flex items-baseline gap-1">
            {value != null ? (
              <span className="text-xl font-mono font-semibold text-circuit-text">{value}</span>
            ) : (
              <span className="text-xl font-mono text-circuit-faint">—</span>
            )}
            {unit ? <span className="text-sm font-mono text-circuit-secondary">{unit}</span> : null}
          </div>
          {basis && (
            <p className="mt-1 text-[10px] font-mono text-circuit-secondary">
              Basis: {basis}
            </p>
          )}
        </div>
        <div className="flex flex-col gap-2">
          {method && (
            <Badge variant="neutral" className="text-[10px]">
              Method: {method}
            </Badge>
          )}
          {sample && (
            <Badge variant="neutral" className="text-[10px]">
              Sample: {sample}
            </Badge>
          )}
          {validationStatus && (
            <Badge
              variant={
                validationStatus === 'valid'
                  ? 'success'
                  : validationStatus === 'invalid' || validationStatus === 'rejected'
                    ? 'error'
                    : validationStatus === 'requires_review' || validationStatus === 'pending_review'
                      ? 'cyan'
                      : 'neutral'
              }
              className="text-[10px]"
            >
              {VALIDATION_LABELS[validationStatus] ?? validationStatus.replace(/_/g, ' ')}
            </Badge>
          )}
          {evidenceReference && (
            <p className="mt-2 text-right text-[10px] font-mono text-circuit-secondary break-all">
              Evidence: {evidenceReference}
            </p>
          )}
        </div>
      </div>
    </Card>
  );
}
