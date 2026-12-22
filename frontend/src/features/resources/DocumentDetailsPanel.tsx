import { useCallback, useEffect, useState } from 'react';
import { X, Download, RefreshCw, Play } from 'lucide-react';
import type {
  ExtractionResult,
  ExtractionStatus,
  IngestionDocument,
  ProcessingEvent,
} from '@/types/ingestion';
import { formatBytes, formatDateTime } from '@/utils/format';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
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

const TERMINAL_EXTRACTION_STATUSES: ExtractionStatus[] = [
  'EXTRACTED',
  'AMBIGUOUS',
  'REJECTED',
];

function extractionStatusVariant(status: ExtractionStatus | undefined) {
  switch (status) {
    case 'EXTRACTED':
      return 'emerald';
    case 'AMBIGUOUS':
      return 'amber';
    case 'REJECTED':
      return 'danger';
    default:
      return 'neutral';
  }
}

function extractionStatusLabel(status: ExtractionStatus | undefined) {
  switch (status) {
    case 'EXTRACTED':
      return 'Extracted';
    case 'AMBIGUOUS':
      return 'Ambiguous';
    case 'REJECTED':
      return 'Rejected';
    case 'UNVERIFIED':
      return 'Unverified';
    default:
      return 'Unknown';
  }
}

export function DocumentDetailsPanel({
  document,
  events,
  onClose,
  onDownload,
}: DocumentDetailsPanelProps) {
  const [extraction, setExtraction] = useState<ExtractionResult | null>(null);
  const [extractionLoading, setExtractionLoading] = useState(false);
  const [extractionError, setExtractionError] = useState<string | null>(null);
  const [extracting, setExtracting] = useState(false);

  const isExtractionTerminal = extraction
    ? TERMINAL_EXTRACTION_STATUSES.includes(extraction.status)
    : false;

  const fetchExtraction = useCallback(async () => {
    if (!document) {
      return;
    }
    setExtractionLoading(true);
    setExtractionError(null);
    try {
      const result = await ingestionService.getExtraction(document.id);
      setExtraction(result);
    } catch (error) {
      setExtractionError(getApiError(error).message);
    } finally {
      setExtractionLoading(false);
    }
  }, [document]);

  useEffect(() => {
    fetchExtraction();
  }, [fetchExtraction]);

  const handleRunExtraction = async () => {
    if (!document) {
      return;
    }
    setExtractionError(null);
    setExtracting(true);
    try {
      await ingestionService.startExtraction(document.id);
      await fetchExtraction();
    } catch (error) {
      setExtractionError(getApiError(error).message);
    } finally {
      setExtracting(false);
    }
  };

  const handleDownload = useCallback(() => {
    if (!document) {
      return;
    }
    onDownload(document.id);
  }, [document, onDownload]);

  if (!document) {
    return null;
  }

  const isTerminal = [
    'COMPLETED',
    'PARTIAL',
    'FAILED',
  ].includes(document.processing_status);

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
            <button
              type="button"
              onClick={handleRunExtraction}
              disabled={extracting || isExtractionTerminal}
              className={`w-full flex items-center justify-center gap-2 rounded-lg px-3 py-2.5 text-sm transition-colors ${
                extracting
                  ? 'border-circuit-border-strong bg-circuit-raised/50 text-circuit-muted cursor-not-allowed opacity-60'
                  : isExtractionTerminal
                    ? 'border-circuit-border-strong bg-circuit-raised/70 text-circuit-muted cursor-not-allowed opacity-60'
                    : 'border-circuit-emerald/40 bg-circuit-emerald/10 text-emerald-300 hover:bg-circuit-emerald/20'
              }`}
            >
              {extracting ? (
                <>
                  <Play className="h-4 w-4 animate-spin" aria-hidden="true" />
                  Extracting…
                </>
              ) : isExtractionTerminal ? (
                <>
                  <Play className="h-4 w-4" aria-hidden="true" />
                  Extraction complete
                </>
              ) : (
                <>
                  <Play className="h-4 w-4" aria-hidden="true" />
                  Run extraction
                </>
              )}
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

      {extractionError && <Alert variant="error">{extractionError}</Alert>}

      <div className="mt-6 border-t border-circuit-border/60 pt-6">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-sm font-semibold text-circuit-text">
            Scientific extraction
          </h3>
          {extractionLoading ? (
            <span className="text-[11px] text-circuit-faint">Loading…</span>
          ) : null}
        </div>

        {extractionLoading ? (
          <div className="flex items-center justify-center py-8 text-circuit-muted">
            Loading extraction…
          </div>
        ) : !extraction ? (
          <div className="rounded-lg border border-circuit-border/60 bg-circuit-void/40 p-4 text-center text-circuit-faint text-sm">
            No extraction has been run yet. Use &ldquo;Run extraction&rdquo; to identify
            materials, properties and evidence from this document.
          </div>
        ) : (
          <>
            <div className="mb-4">
              <p className="eyebrow">Extraction status</p>
              <div className="flex items-center gap-2">
                <Badge variant={extractionStatusVariant(extraction.status)}>
                  {extractionStatusLabel(extraction.status)}
                </Badge>
                <span className="text-[11px] font-mono text-circuit-faint">
                  {extraction.extractor_version} / {extraction.extraction_version}
                </span>
              </div>
              {extraction.materials.length > 0 && (
                <p className="mt-1 text-[11px] text-circuit-muted">
                  {extraction.materials.length} material candidate{extraction.materials.length !== 1 ? 's' : ''},
                  {extraction.properties.length} extracted property{extraction.properties.length !== 1 ? 's' : ''}
                </p>
              )}
            </div>

            {extraction.materials.length > 0 && (
              <div className="space-y-3">
                <h3 className="text-sm font-semibold text-circuit-text mb-2">
                  Material candidates
                </h3>
                <div className="space-y-2">
                  {extraction.materials.map((material) => (
                    <div
                      key={material.id}
                      className="rounded-lg border border-circuit-border/60 bg-circuit-void/40 p-3"
                    >
                      <div className="flex items-center justify-between mb-1">
                        <span className="text-sm font-medium text-circuit-text">
                          {material.name}
                        </span>
                        <Badge variant="cyan">
                          {material.category_candidate ?? 'candidate'}
                        </Badge>
                      </div>
                      {material.canonical_name && (
                        <p className="text-[11px] text-circuit-faint mb-2">
                          Canonical: {material.canonical_name}
                        </p>
                      )}
                      <p className="text-[11px] text-circuit-muted mb-1">
                        {material.source_text}
                      </p>
                      {material.properties.length > 0 && (
                        <div className="mt-2 space-y-1">
                          <p className="text-[10px] font-mono text-circuit-faint">
                            Properties
                          </p>
                          {material.properties.map((prop) => (
                            <div
                              key={prop.id}
                              className="flex items-center gap-2 text-[11px]"
                            >
                              <span className="w-24 text-circuit-muted">
                                {prop.property_name}
                              </span>
                              <span className="text-circuit-text">
                                {prop.raw_value}{prop.raw_unit ? ` ${prop.raw_unit}` : ''}
                              </span>
                              {prop.canonical_unit && (
                                <span className="text-circuit-faint">
                                  ≈ {prop.normalised_value} {prop.canonical_unit}
                                </span>
                              )}
                              <Badge
                                variant={extractionStatusVariant(
                                  prop.confidence >= 0.6 ? 'EXTRACTED' : 'AMBIGUOUS'
                                ) as 'emerald' | 'amber' | 'danger' | 'neutral'}
                              >
                                {Math.round(prop.confidence * 100)}%
                              </Badge>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  ))}
                </div>
              </div>
            )}

            <div className="mt-4 border-t border-circuit-border/60 pt-3">
              <h3 className="text-sm font-semibold text-circuit-text mb-2">
                Processing event timeline
              </h3>
              <ProcessingEventTimeline events={events} />
            </div>
          </>
        )}
      </div>
    </Card>
  );
}
