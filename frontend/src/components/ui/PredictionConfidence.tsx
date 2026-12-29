import { AlertCircle, Info } from 'lucide-react';
import { cn } from '@/utils/cn';

interface PredictionConfidenceProps {
  /** Confidence score 0–1, or null when not available */
  confidence: number | null | undefined;
  /** Whether the prediction is based on a trained model or a baseline */
  isTrained?: boolean;
  /** Data sufficiency flag from the backend */
  dataSufficient?: boolean | null;
  /** Additional label text */
  label?: string;
  className?: string;
}

export function PredictionConfidence({
  confidence,
  isTrained = false,
  dataSufficient = true,
  label,
  className,
}: PredictionConfidenceProps) {
  const hasConfidence = confidence != null && !Number.isNaN(confidence);
  const pct = hasConfidence ? Math.round(confidence * 100) : null;

  const tone =
    !dataSufficient
      ? 'neutral'
      : pct != null
        ? pct >= 70
          ? 'success'
          : pct >= 40
            ? 'warning'
            : 'error'
        : 'neutral';

  return (
    <div
      className={cn(
        'inline-flex items-center gap-2 rounded border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.12em]',
        className,
      )}
    >
      {tone === 'neutral' && !dataSufficient ? (
        <Info className="h-3.5 w-3.5 text-circuit-muted" aria-hidden="true" />
      ) : null}
      <span
        className={cn(
          'flex items-center gap-1',
          tone === 'success'
            ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss'
            : tone === 'warning'
              ? 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning'
              : tone === 'error'
                ? 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error'
                : 'border-circuit-border bg-circuit-paper text-circuit-muted',
        )}
      >
        {label ? <span>{label} </span> : null}
        {!dataSufficient ? (
          <span>Insufficient data</span>
        ) : hasConfidence ? (
          <span>{pct}% confidence</span>
        ) : (
          <span>Not scored</span>
        )}
      </span>
      {!dataSufficient ? (
        <AlertCircle
          className="h-3.5 w-3.5 text-circuit-warning"
          aria-label="Baseline estimate — not a trained model prediction"
        />
      ) : null}
      {!isTrained && dataSufficient && hasConfidence ? (
        <span className="text-circuit-muted">baseline</span>
      ) : null}
    </div>
  );
}

export function DeterministicVsPredictedBadge({
  type,
}: {
  type: 'deterministic' | 'predicted';
}) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.12em]',
        type === 'deterministic'
          ? 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss'
          : 'border-circuit-dusty-blue/30 bg-circuit-dusty-blue/10 text-circuit-ink',
      )}
    >
      {type === 'deterministic' ? (
        <>
          <span>Deterministic</span>
        </>
      ) : (
        <>
          <span>Predicted</span>
        </>
      )}
    </span>
  );
}

interface DataProvenanceLabelProps {
  source?: string | null;
  extractionVersion?: string | null;
  evidenceRecord?: string | null;
  confidence?: number | null;
  className?: string;
}

export function DataProvenanceLabel({
  source,
  extractionVersion,
  evidenceRecord,
  confidence,
  className,
}: DataProvenanceLabelProps) {
  const hasProvenance = Boolean(source || extractionVersion || evidenceRecord);

  return (
    <div
      className={cn(
        'flex flex-col gap-1',
        className,
      )}
    >
      {!hasProvenance ? (
        <span className="font-mono text-[10px] text-circuit-muted uppercase tracking-[0.14em]">
          No provenance link
        </span>
      ) : (
        <>
          {source && (
            <div className="flex items-center gap-1.5">
              <span className="font-mono text-[10px] text-circuit-faint uppercase tracking-[0.14em]">
                Source
              </span>
              <span className="font-mono text-[10px] text-circuit-text">{source}</span>
            </div>
          )}
          {extractionVersion && (
            <div className="flex items-center gap-1.5">
              <span className="font-mono text-[10px] text-circuit-faint uppercase tracking-[0.14em]">
                Extraction
              </span>
              <span className="font-mono text-[10px] text-circuit-text">
                {extractionVersion.slice(0, 8)}…
              </span>
            </div>
          )}
          {evidenceRecord && (
            <div className="flex items-center gap-1.5">
              <span className="font-mono text-[10px] text-circuit-faint uppercase tracking-[0.14em]">
                Evidence
              </span>
              <span className="font-mono text-[10px] text-circuit-text">
                {evidenceRecord.slice(0, 8)}…
              </span>
            </div>
          )}
          {confidence != null && (
            <PredictionConfidence confidence={confidence} label="Confidence" />
          )}
        </>
      )}
    </div>
  );
}

interface QualityStatusBadgeProps {
  status: 'verified' | 'pending_review' | 'anomalous' | 'rejected' | 'superseded';
  className?: string;
}

const QUALITY_TONES: Record<string, string> = {
  verified: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
  pending_review: 'border-circuit-dusty-blue/30 bg-circuit-dusty-blue/10 text-circuit-ink',
  anomalous: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
  rejected: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
  superseded: 'border-circuit-border bg-circuit-paper text-circuit-muted',
};

const QUALITY_LABELS: Record<string, string> = {
  verified: 'Verified',
  pending_review: 'Pending Review',
  anomalous: 'Anomalous',
  rejected: 'Rejected',
  superseded: 'Superseded',
};

export function QualityStatusBadge({
  status,
  className,
}: QualityStatusBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.12em]',
        QUALITY_TONES[status] ?? QUALITY_TONES.verified,
        className,
      )}
    >
      {QUALITY_LABELS[status] ?? status}
    </span>
  );
}

interface AnomalySeverityBadgeProps {
  severity: 'low' | 'medium' | 'high' | 'critical';
  className?: string;
}

const SEVERITY_TONES: Record<string, string> = {
  low: 'border-circuit-moss/30 bg-circuit-moss/10 text-circuit-moss',
  medium: 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning',
  high: 'border-circuit-error/30 bg-circuit-error/10 text-circuit-error',
  critical: 'border-circuit-error bg-circuit-error/20 text-white',
};

const SEVERITY_LABELS: Record<string, string> = {
  low: 'Low',
  medium: 'Medium',
  high: 'High',
  critical: 'Critical',
};

export function AnomalySeverityBadge({
  severity,
  className,
}: AnomalySeverityBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1 rounded border px-2.5 py-0.5 font-mono text-[10px] font-medium uppercase tracking-[0.12em]',
        SEVERITY_TONES[severity] ?? SEVERITY_TONES.low,
        className,
      )}
    >
      {SEVERITY_LABELS[severity] ?? severity}
    </span>
  );
}

interface StaleDataWarningProps {
  stale?: boolean;
  insufficient?: boolean;
  lastUpdated?: string | null;
  className?: string;
}

export function StaleDataWarning({
  stale = false,
  insufficient = false,
  lastUpdated,
  className,
}: StaleDataWarningProps) {
  if (!stale && !insufficient) return null;

  return (
    <div
      className={cn(
        'flex items-center gap-2 rounded border px-3 py-2 text-xs',
        insufficient
          ? 'border-circuit-warning/30 bg-circuit-warning/10 text-circuit-warning'
          : 'border-circuit-dusty-blue/30 bg-circuit-dusty-blue/10 text-circuit-ink',
        className,
      )}
    >
      {insufficient ? (
        <>
          <AlertCircle className="h-3.5 w-3.5 shrink-0" aria-hidden="true" />
          <span>Insufficient data — showing baseline estimate, not a trained prediction</span>
        </>
      ) : (
        <>
          <Info className="h-3.5 w-3.5 shrink-0 text-circuit-dusty-blue" aria-hidden="true" />
          <span>
            Data may be stale
            {lastUpdated ? ` (last updated {formatDateTime(lastUpdated)})` : ''}
          </span>
        </>
      )}
    </div>
  );
}

