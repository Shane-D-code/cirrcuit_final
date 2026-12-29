import { Card } from '@/components/ui/Card';
import { ClipboardList, FileText, Microscope } from 'lucide-react';
import { cn } from '@/utils/cn';

interface AssessmentResultCardProps {
  requirement: string;
  requiredRange?: string | null;
  observedValue?: string | null;
  unit?: string | null;
  comparability?: string | null;
  standardClause?: string | null;
  evidence?: string | null;
  explanation?: string | null;
  missingTests?: string | null;
  furtherTesting?: string | null;
  outcome:
    | 'SATISFIED'
    | 'PARTIALLY_SATISFIED'
    | 'NOT_SATISFIED'
    | 'EVIDENCE_MISSING'
    | 'REQUIRES_TECHNICAL_REVIEW';
  className?: string;
}

const OUTCOME_TONE: Record<string, string> = {
  SATISFIED: 'border-circuit-accent/40 bg-circuit-accent/10 text-circuit-accent',
  PARTIALLY_SATISFIED: 'border-circuit-warning/40 bg-circuit-warning/10 text-circuit-ink',
  NOT_SATISFIED: 'border-circuit-error/40 bg-circuit-error/10 text-circuit-error',
  EVIDENCE_MISSING: 'border-circuit-border bg-circuit-surface text-circuit-secondary',
  REQUIRES_TECHNICAL_REVIEW: 'border-circuit-info/40 bg-circuit-info/10 text-circuit-text',
};

const OUTCOME_LABELS: Record<string, string> = {
  SATISFIED: 'Satisfied',
  PARTIALLY_SATISFIED: 'Partially Satisfied',
  NOT_SATISFIED: 'Not Satisfied',
  EVIDENCE_MISSING: 'Evidence Missing',
  REQUIRES_TECHNICAL_REVIEW: 'Requires Technical Review',
};

export function AssessmentResultCard({
  requirement,
  requiredRange,
  observedValue,
  unit,
  comparability,
  standardClause,
  evidence,
  explanation,
  missingTests,
  furtherTesting,
  outcome,
  className,
}: AssessmentResultCardProps) {
  return (
    <Card className={cn('overflow-hidden', className)}>
      <div className="px-6 py-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
              Requirement
            </p>
            <h3 className="mt-0.5 text-sm font-medium text-circuit-text">{requirement}</h3>
          </div>
          <span className={cn(
            'inline-flex items-center gap-1 rounded-lg border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.14em] shrink-0',
            OUTCOME_TONE[outcome],
          )}>
            {OUTCOME_LABELS[outcome]}
          </span>
        </div>
      </div>

      <div className="border-t border-circuit-border/70 px-6 py-5">
        <dl className="grid gap-x-4 gap-y-3 md:grid-cols-3">
          {requiredRange && (
            <>
              <dt className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                Required range
              </dt>
              <dd className="text-sm font-mono text-circuit-text">{requiredRange}</dd>
            </>
          )}
          {observedValue != null && (
            <>
              <dt className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                Observed value
              </dt>
              <dd className="flex items-baseline gap-1 text-sm font-mono text-circuit-text">
                {observedValue}
                {unit ? <span className="text-circuit-secondary">{unit}</span> : null}
              </dd>
            </>
          )}
          {comparability && (
            <>
              <dt className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                Comparability
              </dt>
              <dd className="text-sm text-circuit-text">{comparability}</dd>
            </>
          )}
          {standardClause && (
            <>
              <dt className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                Standard clause
              </dt>
              <dd className="text-sm font-mono text-circuit-text break-all">{standardClause}</dd>
            </>
          )}
        </dl>
      </div>

      {evidence || explanation || missingTests || furtherTesting ? (
        <div className="border-t border-circuit-border/70 px-6 py-5 space-y-3">
          {evidence && (
            <div className="flex items-start gap-2">
              <FileText className="mt-0.5 h-3.5 w-3.5 shrink-0 text-circuit-secondary" aria-hidden="true" />
              <div className="min-w-0">
                <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                  Evidence
                </p>
                <p className="mt-0.5 text-sm leading-relaxed text-circuit-secondary break-all">
                  {evidence}
                </p>
              </div>
            </div>
          )}
          {explanation && (
            <div className="flex items-start gap-2">
              <Microscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-circuit-secondary" aria-hidden="true" />
              <div className="min-w-0">
                <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary">
                  Explanation
                </p>
                <p className="mt-0.5 text-sm leading-relaxed text-circuit-secondary break-all">
                  {explanation}
                </p>
              </div>
            </div>
          )}
          {missingTests && (
            <div className="flex items-start gap-2 rounded-lg border border-circuit-error/20 bg-circuit-error/5 p-3">
              <ClipboardList className="mt-0.5 h-3.5 w-3.5 shrink-0 text-circuit-error" aria-hidden="true" />
              <div className="min-w-0">
                <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-error">
                  Missing tests
                </p>
                <p className="mt-0.5 text-sm leading-relaxed text-circuit-secondary break-all">
                  {missingTests}
                </p>
              </div>
            </div>
          )}
          {furtherTesting && (
            <div className="flex items-start gap-2 rounded-lg border border-circuit-info/20 bg-circuit-info/5 p-3">
              <Microscope className="mt-0.5 h-3.5 w-3.5 shrink-0 text-circuit-info" aria-hidden="true" />
              <div className="min-w-0">
                <p className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-info">
                  Further testing
                </p>
                <p className="mt-0.5 text-sm leading-relaxed text-circuit-secondary break-all">
                  {furtherTesting}
                </p>
              </div>
            </div>
          )}
        </div>
      ) : null}
    </Card>
  );
}
