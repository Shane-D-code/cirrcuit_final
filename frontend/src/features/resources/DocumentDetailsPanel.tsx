import { useCallback } from 'react';
import { X, Download, RefreshCw } from 'lucide-react';
import {
  IngestionDocument,
  ProcessingEvent,
  TERMINAL_PROCESSING_STATUSES,
} from '@/types/ingestion';
import { formatBytes, formatDateTime } from '@/utils/format';
import { Alert } from '@/components/ui/Alert';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { JobStatusBadge } from './JobStatusBadge';
import { ProcessingEventTimeline } from './ProcessingEventTimeline';

interface DocumentDetailsPanelProps {
  document: IngestionDocument | null;
  events: ProcessingEvent[];
  onClose: () => void;
  onDownload: (documentId: string) => void;
  isLoadingEvents: boolean;
}

const EXTRACTION_NOTICE =
  'Scientific content extraction is scheduled for the next processing stage.';

export function DocumentDetailsPanel({
  document,
  events,
  onClose,
  onDownload,
  isLoadingEvents,
}: DocumentDetailsPanelProps) {
  const isTerminal = document
    ? TERMINAL_PROCESSING_STATUSES.includes(document.processing_status)
    : false;

  const handleDownload = useCallback(() => {
    if (document) {
      onDownload(document.id);
    }
  }, [document, onDownload]);

  if (!document) {
    return null;
  }

  return (
    <Card className="mt-8">
      <div className="flex items-center justify-between border-b border-circuit-border/60 pb-4">
        <div>
          <h2 className="text-base font-semibold tracking-tight text-circuit-text">
            Document details
          </h2>
          <p className="mt-1 text-xs text-circuit-faint">
            Document ID: {document.id}
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          className="rounded-lg p-2 text-circuit-faint hover:text-circuit-text hover:bg-circuit-overlay/40"
          aria-label="Close details"
        >
          <X className="h-5 w-5" aria-hidden="true" />
        </button>
      </div>

      <div className="pt-6 grid gap-6 sm:grid-cols-4">
        <div className="col-span-4 sm:col-span-3 space-y-3">
          <div>
            <p className="eyebrow">Original filename</p>
            <p className="mt-1 text-sm text-circuit-text break-all">
              {document.original_filename}
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <p className="eyebrow">Format</p>
              <p className="mt-1 text-sm text-circuit-text">
                {document.detected_format}
              </p>
            </div>
            <div>
              <p className="eyebrow">Size</p>
              <p className="mt-1 text-sm text-circuit-text">
                {formatBytes(document.file_size_bytes)}
              </p>
            </div>
            <div>
              <p className="eyebrow">Uploaded</p>
              <p className="mt-1 text-sm text-circuit-text">
                {formatDateTime(document.created_at)}
              </p>
            </div>
          </div>
          <div>
            <p className="eyebrow">SHA-256 checksum</p>
            <p className="mt-1 text-[11px] font-mono text-circuit-text break-all">
              {document.sha256_checksum}
            </p>
          </div>
          <div>
            <p className="eyebrow">Registry status</p>
            <p className="mt-1">
              <Badge
                variant={
                  document.status === 'ARCHIVED'
                    ? 'neutral'
                    : document.status === 'DELETED'
                      ? 'danger'
                      : 'emerald'
                }
              >
                {document.status === 'ARCHIVED' ? 'Archived' : document.status === 'DELETED' ? 'Deleted' : 'Active'}
              </Badge>
            </p>
          </div>
          <div>
            <p className="eyebrow">Processing status</p>
            <p className="mt-1">
              <JobStatusBadge status={document.processing_status} />
              {document.latest_job && document.latest_job.progress_percentage > 0 && (
                <span className="ml-2 inline-block text-[10px] font-mono text-circuit-faint">
                  {document.latest_job.progress_percentage}%
                </span>
              )}
            </p>
            {!isTerminal && (
              <p className="mt-1 text-[11px] text-circuit-faint">
                Processing is in progress. Status refreshes automatically.
              </p>
            )}
          </div>
          <div>
            <p className="eyebrow">Extraction stage</p>
            <Alert variant="info" className="mt-1 text-[11px]">
              {EXTRACTION_NOTICE}
            </Alert>
          </div>
        </div>

        <div className="col-span-4 sm:col-span-1">
          <div className="space-y-3">
            <button
              type="button"
              onClick={handleDownload}
              className="w-full flex items-center justify-center gap-2 border border-circuit-emerald/40 bg-circuit-emerald/10 rounded-lg px-3 py-2.5 text-sm text-emerald-300 hover:bg-circuit-emerald/20 transition-colors"
              title="Download original document"
            >
              <Download className="h-4 w-4" aria-hidden="true" />
              Download original
            </button>
            {document.status === 'ACTIVE' && (
              <button
                type="button"
                className="w-full flex items-center justify-center gap-2 border border-circuit-border-strong bg-circuit-raised/70 rounded-lg px-3 py-2.5 text-sm text-circuit-text hover:bg-circuit-overlay transition-colors"
                title="Refresh status"
              >
                <RefreshCw className="h-4 w-4" aria-hidden="true" />
                Refresh
              </button>
            )}
          </div>
        </div>
      </div>

      <div className="mt-6 border-t border-circuit-border/60 pt-6">
        <h3 className="text-sm font-semibold text-circuit-text mb-3">
          Processing event timeline
        </h3>
        {isLoadingEvents ? (
          <div className="flex items-center justify-center py-8 text-circuit-muted">
            Loading events…
          </div>
        ) : (
          <ProcessingEventTimeline events={events} />
        )}
      </div>
    </Card>
  );
}
