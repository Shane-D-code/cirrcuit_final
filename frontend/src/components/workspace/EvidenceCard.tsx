import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { cn } from '@/utils/cn';

interface EvidenceCardProps {
  source: string;
  reference: string;
  value?: string | null;
  reliability?: string | null;
  status?: string | null;
  className?: string;
}

const STATUS_TONES: Record<string, string> = {
  verified: 'border-circuit-accent/40 bg-circuit-accent/10 text-circuit-accent',
  pending_review: 'border-circuit-info/40 bg-circuit-info/10 text-circuit-text',
  pending_review_alt: 'border-circuit-info/40 bg-circuit-info/10 text-circuit-text',
  rejected: 'border-circuit-error/40 bg-circuit-error/10 text-circuit-error',
  superseded: 'border-circuit-border bg-circuit-surface text-circuit-secondary',
};

const STATUS_LABELS: Record<string, string> = {
  verified: 'Verified',
  pending_review: 'Pending Review',
  pending_review_alt: 'Pending Review',
  rejected: 'Rejected',
  superseded: 'Superseded',
};

export function EvidenceCard({
  source,
  reference,
  value,
  reliability,
  status,
  className,
}: EvidenceCardProps) {
  return (
    <Card className={cn('p-5', className)}>
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div className="min-w-0 flex-1">
          <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
            Source
          </p>
          <p className="mt-0.5 text-sm font-medium text-circuit-text truncate">{source}</p>
          <p className="mt-1 text-[10px] font-mono text-circuit-secondary break-all">
            {reference}
          </p>
        </div>
        <div className="flex flex-col gap-2">
          {value != null && (
            <div className="text-right">
              <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                Extracted value
              </p>
              <p className="text-sm font-mono text-circuit-text">{value}</p>
            </div>
          )}
          {reliability && (
            <Badge variant="neutral" className="text-[10px]">
              Reliability: {reliability}
            </Badge>
          )}
          {status && <StatusBadgeInline status={status} />}
        </div>
      </div>
    </Card>
  );
}

function StatusBadgeInline({ status }: { status: string | null }) {
  if (!status) return null;
  return (
    <span className={cn(
      'inline-flex items-center gap-1 rounded-lg border px-2 py-0.5 font-mono text-[9px] font-medium uppercase tracking-[0.14em]',
      STATUS_TONES[status] ?? STATUS_TONES.superseded,
    )}>
      {STATUS_LABELS[status] ?? status.replace(/_/g, ' ')}
    </span>
  );
}
