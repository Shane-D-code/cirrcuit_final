import { useState } from 'react';
import { Download, Trash2, Archive, FileText } from 'lucide-react';
import {
  IngestionDocument,
  ProcessingStatus,
} from '@/types/ingestion';
import { formatBytes, formatDateTime } from '@/utils/format';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { JobStatusBadge } from './JobStatusBadge';

interface DocumentLibraryProps {
  documents: IngestionDocument[];
  onDownload: (documentId: string) => void;
  onArchive: (documentId: string) => void;
  onDelete: (documentId: string) => void;
  onSelect: (documentId: string) => void;
  isLoading: boolean;
}

export function DocumentLibrary({
  documents,
  onDownload,
  onArchive,
  onDelete,
  onSelect,
  isLoading,
}: DocumentLibraryProps) {
  const [deleteConfirm, setDeleteConfirm] = useState<string | null>(null);
  const [errors, setErrors] = useState<Record<string, string>>({});

  const handleDownload = (documentId: string) => {
    setErrors({});
    onDownload(documentId);
  };

  const handleArchive = async (documentId: string) => {
    setErrors({});
    try {
      await ingestionService.archiveDocument(documentId);
      onArchive(documentId);
    } catch (error) {
      setErrors({ [documentId]: getApiError(error).message });
    }
  };

  const handleDelete = async (documentId: string) => {
    setErrors({});
    try {
      await ingestionService.deleteDocument(documentId);
      setDeleteConfirm(null);
      onDelete(documentId);
    } catch (error) {
      setErrors({ [documentId]: getApiError(error).message });
    }
  };

  const TERMINAL_STATUSES: ProcessingStatus[] = [
    'COMPLETED',
    'PARTIAL',
    'FAILED',
  ];

  const isTerminal = (status: ProcessingStatus | undefined) =>
    status ? TERMINAL_STATUSES.includes(status) : false;

  if (isLoading) {
    return (
      <div className="flex min-h-[240px] items-center justify-center px-6 py-12 text-sm text-circuit-secondary">
        Loading document library…
      </div>
    );
  }

  if (documents.length === 0) {
    return (
      <div className="flex min-h-[200px] flex-col items-center justify-center px-6 py-8 text-center">
        <span className="flex h-10 w-10 items-center justify-center rounded-full border border-circuit-border bg-circuit-surface text-circuit-secondary">
          <FileText className="h-4 w-4" aria-hidden="true" />
        </span>
        <h3 className="mt-3 text-base font-semibold tracking-tight text-circuit-text">
          No documents yet
        </h3>
        <p className="mt-1 max-w-sm text-sm leading-relaxed text-circuit-secondary">
          Upload your first industrial document with the Document intake panel above to
          begin building material intelligence.
        </p>
      </div>
    );
  }

  return (
    <div>
      <div className="overflow-x-auto">
        <table className="w-full min-w-[720px] text-sm">
          <thead>
            <tr className="border-b border-circuit-border/60 text-left text-[11px] uppercase tracking-[0.14em] text-circuit-secondary">
              <th className="whitespace-nowrap px-4 py-3 font-medium first:pl-5">Document</th>
              <th className="whitespace-nowrap px-4 py-3 font-medium">Format</th>
              <th className="whitespace-nowrap px-4 py-3 font-medium">Size</th>
              <th className="whitespace-nowrap px-4 py-3 font-medium">Uploaded by</th>
              <th className="whitespace-nowrap px-4 py-3 font-medium">Uploaded</th>
              <th className="whitespace-nowrap px-4 py-3 font-medium">Processing status</th>
              <th className="whitespace-nowrap px-4 py-3 text-right font-medium last:pr-5">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-circuit-border/50">
            {documents.map((document) => {
              const error = errors[document.id];
              return (
                <tr
                  key={document.id}
                  className="transition-colors hover:bg-circuit-surface/60"
                >
                  <td className="px-4 py-3 align-middle first:pl-5">
                    <div className="flex min-w-0 flex-wrap items-center gap-x-2 gap-y-1">
                      <button
                        type="button"
                        onClick={() => onSelect(document.id)}
                        className="min-w-0 max-w-[220px] truncate text-left text-sm font-medium text-circuit-text underline-offset-4 hover:text-circuit-primary hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
                        aria-label={`View details for ${document.original_filename}`}
                        title={document.original_filename}
                      >
                        {document.original_filename}
                      </button>
                      {error && (
                        <span className="text-xs text-circuit-error" role="alert">
                          {error}
                        </span>
                      )}
                    </div>
                    <span className="mt-0.5 block text-[11px] font-mono text-circuit-secondary">
                      {document.sha256_checksum.slice(0, 16)}…
                    </span>
                  </td>
                  <td className="px-4 py-3 align-middle">
                    <Badge variant="cyan">{document.detected_format}</Badge>
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-middle text-circuit-text">
                    {formatBytes(document.file_size_bytes)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-middle text-circuit-text">
                    {document.uploaded_by_name ?? document.uploaded_by.slice(0, 8)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-middle text-circuit-text">
                    {formatDateTime(document.created_at)}
                  </td>
                  <td className="whitespace-nowrap px-4 py-3 align-middle">
                    <JobStatusBadge status={document.processing_status} />
                    {document.latest_job && (
                      <span className="ml-2 text-[10px] font-mono text-circuit-secondary">
                        {document.latest_job.progress_percentage}%
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-3 text-right align-middle last:pr-5">
                    <div className="flex items-center justify-end gap-1">
                      <button
                        type="button"
                        onClick={() => handleDownload(document.id)}
                        className="rounded-md p-2 text-circuit-secondary transition-colors hover:bg-circuit-surface hover:text-circuit-primary focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
                        title="Download original"
                        aria-label={`Download ${document.original_filename}`}
                      >
                        <Download className="h-4 w-4" aria-hidden="true" />
                      </button>
                      {!isTerminal(document.processing_status) &&
                      document.status !== 'ARCHIVED' ? (
                        <button
                          type="button"
                          onClick={() => handleArchive(document.id)}
                          className="rounded-md p-2 text-circuit-warning transition-colors hover:bg-circuit-surface focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
                          title="Archive"
                          aria-label={`Archive ${document.original_filename}`}
                        >
                          <Archive className="h-4 w-4" aria-hidden="true" />
                        </button>
                      ) : null}
                      <button
                        type="button"
                        onClick={() => setDeleteConfirm(document.id)}
                        className="rounded-md p-2 text-circuit-secondary transition-colors hover:bg-circuit-surface hover:text-circuit-error focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
                        title="Delete"
                        aria-label={`Delete ${document.original_filename}`}
                      >
                        <Trash2 className="h-4 w-4" aria-hidden="true" />
                      </button>
                    </div>
                  </td>
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>

      {deleteConfirm && (
        <div className="m-4 flex flex-wrap items-center gap-3 rounded-lg border border-circuit-border/60 bg-circuit-surface/60 p-3">
          <span className="min-w-0 text-sm text-circuit-text">
            Delete "{documents.find((document) => document.id === deleteConfirm)?.original_filename}"?
          </span>
          <Button
            variant="danger"
            size="sm"
            onClick={() => {
              const target = documents.find((document) => document.id === deleteConfirm);
              if (target) {
                handleDelete(target.id);
              }
            }}
          >
            Delete
          </Button>
          <Button variant="ghost" size="sm" onClick={() => setDeleteConfirm(null)}>
            Cancel
          </Button>
        </div>
      )}
    </div>
  );
}
