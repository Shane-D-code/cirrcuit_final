import { FileText, Shield } from 'lucide-react';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { StatusBadge } from '@/components/common/StatusBadge';

export interface EvidenceRecordDetail {
  documentName?: string | null;
  documentId?: string | null;
  pageNumber?: number | null;
  tableIdentifier?: string | null;
  cellReference?: string | null;
  originalText?: string | null;
  normalisedValue?: string | number | null;
  normalisedUnit?: string | null;
  confidenceScore?: number | null;
  verificationStatus?: string | null;
}

interface EvidenceDrawerProps {
  open: boolean;
  onClose: () => void;
  title?: string;
  evidence: EvidenceRecordDetail | null;
  children?: React.ReactNode;
}

export function EvidenceDrawer({
  open,
  onClose,
  title = 'Source Evidence',
  evidence,
  children,
}: EvidenceDrawerProps) {
  return (
    <DetailDrawer open={open} onClose={onClose} title={title} icon={Shield}>
      {evidence ? (
        <div className="space-y-5">
          <div className="rounded border border-circuit-border bg-circuit-card/60 p-4 space-y-3">
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <FileText className="h-4 w-4 shrink-0 text-circuit-cyan-dark" aria-hidden="true" />
                <span className="text-sm font-medium text-circuit-text truncate">
                  {evidence.documentName ?? evidence.documentId ?? 'Source document'}
                </span>
              </div>
              {evidence.verificationStatus ? (
                <StatusBadge status={evidence.verificationStatus} />
              ) : null}
            </div>

            <dl className="grid grid-cols-2 gap-3 pt-2 border-t border-circuit-border font-mono text-xs">
              <div>
                <dt className="text-[10px] uppercase tracking-[0.16em] text-circuit-muted">Page</dt>
                <dd className="mt-0.5 text-circuit-text">
                  {evidence.pageNumber != null ? `Page ${evidence.pageNumber}` : '—'}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.16em] text-circuit-muted">Table / Cell</dt>
                <dd className="mt-0.5 text-circuit-text">
                  {[evidence.tableIdentifier, evidence.cellReference].filter(Boolean).join(' · ') || '—'}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.16em] text-circuit-muted">Normalised</dt>
                <dd className="mt-0.5 text-circuit-cyan-dark font-medium">
                  {evidence.normalisedValue != null
                    ? `${evidence.normalisedValue}${evidence.normalisedUnit ? ` ${evidence.normalisedUnit}` : ''}`
                    : '—'}
                </dd>
              </div>
              <div>
                <dt className="text-[10px] uppercase tracking-[0.16em] text-circuit-muted">Confidence</dt>
                <dd className="mt-0.5 text-circuit-text">
                  {evidence.confidenceScore != null
                    ? `${Math.round(evidence.confidenceScore * 100)}%`
                    : '—'}
                </dd>
              </div>
            </dl>
          </div>

          <div>
            <p className="eyebrow mb-1.5">Original Source Text</p>
            <blockquote className="rounded border border-circuit-border bg-circuit-card p-3.5 font-mono text-xs leading-relaxed text-circuit-text whitespace-pre-wrap">
              {evidence.originalText || 'No raw source excerpt recorded.'}
            </blockquote>
          </div>

          {children}
        </div>
      ) : (
        children ?? (
          <p className="text-sm text-circuit-muted">
            Select a property or extracted value to inspect its source evidence.
          </p>
        )
      )}
    </DetailDrawer>
  );
}
