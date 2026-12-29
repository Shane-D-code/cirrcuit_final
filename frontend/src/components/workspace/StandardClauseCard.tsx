import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { cn } from '@/utils/cn';

interface StandardClauseCardProps {
  clauseNumber: string;
  title?: string | null;
  requirement?: string | null;
  unit?: string | null;
  minValue?: number | null;
  maxValue?: number | null;
  testMethod?: string | null;
  verificationStatus?: 'verified' | 'unverified';
  applicableMaterial?: string | null;
  className?: string;
}

export function StandardClauseCard({
  clauseNumber,
  title,
  requirement,
  unit,
  minValue,
  maxValue,
  testMethod,
  verificationStatus,
  applicableMaterial,
  className,
}: StandardClauseCardProps) {
  const isVerified = verificationStatus === 'verified';
  const hasRange = minValue != null || maxValue != null;

  return (
    <Card className={cn('p-5', className)}>
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
            Clause {clauseNumber}
          </p>
          {title ? (
            <p className="mt-0.5 text-sm font-medium text-circuit-text">{title}</p>
          ) : null}
          {requirement && (
            <p className="mt-1.5 text-sm leading-relaxed text-circuit-secondary">{requirement}</p>
          )}
        </div>
        <div className="flex flex-col gap-2">
          <Badge
            variant={isVerified ? 'success' : 'neutral'}
            className="text-[10px]"
          >
            {isVerified ? 'Verified' : 'Unverified'}
          </Badge>
          {testMethod && (
            <Badge variant="neutral" className="text-[10px]">
              {testMethod}
            </Badge>
          )}
        </div>
      </div>

      {hasRange || unit ? (
        <div className="mt-4 pt-4 border-t border-circuit-border/70">
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary mb-1">
            Required range
          </p>
          <div className="flex items-baseline gap-2">
            {minValue != null ? (
              <span className="font-mono text-circuit-text">≥ {minValue}</span>
            ) : null}
            {unit ? <span className="font-mono text-circuit-secondary">{unit}</span> : null}
            {maxValue != null ? (
              <span className="ml-2 font-mono text-circuit-text">≤ {maxValue}</span>
            ) : null}
            {!hasRange && <span className="font-mono text-circuit-faint">—</span>}
          </div>
        </div>
      ) : null}

      {applicableMaterial && (
        <div className="mt-4 pt-4 border-t border-circuit-border/70">
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
            Applies to
          </p>
          <p className="mt-0.5 text-sm text-circuit-secondary break-all">{applicableMaterial}</p>
        </div>
      )}
    </Card>
  );
}
