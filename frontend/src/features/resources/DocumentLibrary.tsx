import { useState } from 'react';
import { Download, Trash2, Archive } from 'lucide-react';
import {
  IngestionDocument,
  ProcessingStatus,
} from '@/types/ingestion';
import { formatBytes, formatDateTime } from '@/utils/format';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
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
      <Card className="p-6">
        <div className="flex items-center justify-center py-14 text-circuit-muted">
          Loading document library…
        </div>
      </Card>
    );
  }

  if (documents.length === 0) {
    return (
      <Card className="p-6">
        <div className="flex flex-col items-center justify-center py-14 text-center">
          <h3 className="text-sm font-semibold text-circuit-text">No documents yet</h3>
          <p className="mt-1 text-sm text-circuit-muted">
            Upload your first industrial document from the upload area above.
          </p>
        </div>
      </Card>
    );
  }

  return (
    <Card>
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <thead>
            <tr className="border-b border-circuit-border/60 text-left text-[11px] uppercase tracking-[0.14em] text-circuit-faint">
              <th className="pb-3 font-medium">Document</th>
              <th className="pb-3 font-medium">Format</th>
              <th className="pb-3 font-medium">Size</th>
              <th className="pb-3 font-medium">Uploaded by</th>
              <th className="pb-3 font-medium">Uploaded</th>
              <th className="pb-3 font-medium">Processing status</th>
              <th className="pb-3 font-medium text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-circuit-border/50">
            {documents.map((document) => {
              const error = errors[document.id];
              return (
                <tr
                  key={document.id}
                  className="hover:bg-circuit-overlay/30 transition-colors"
                >
                  <td className="py-4">
                    <div className="flex items-center gap-3">
                      <button
                        type="button"
                        onClick={() => onSelect(document.id)}
                        className="text-sm text-circuit-text hover:text-circuit-emerald underline-offset-4 hover:underline"
                        aria-label={`View details for ${document.original_filename}`}
                      >
                        {document.original_filename}
                      </button>
                      {error && (
                        <span className="text-red-300 text-xs" role="alert">
                          {error}
                        </span>
                      )}
                    </div>
                    <span className="block text-[11px] font-mono text-circuit-faint">
                      {document.sha256_checksum.slice(0, 16)}…
                    </span>
                  </td>
                  <td className="py-4">
                    <Badge variant="cyan">{document.detected_format}</Badge>
                  </td>
                  <td className="py-4 text-circuit-text">{formatBytes(document.file_size_bytes)}</td>
                  <td className="py-4 text-circuit-text">
                    {document.uploaded_by_name ?? document.uploaded_by.slice(0, 8)}
                  </td>
                  <td className="py-4 text-circuit-text">
                    {formatDateTime(document.created_at)}
                  </td>
                  <td className="py-4">
                    <JobStatusBadge status={document.processing_status} />
                    {document.latest_job && (
                      <span className="ml-2 text-[10px] font-mono text-circuit-faint">
                        {document.latest_job.progress_percentage}%
                      </span>
                    )}
                  </td>
                  <td className="py-4 text-right">
                    <div className="flex items-center justify-end gap-2">
                      <button
                        type="button"
                        onClick={() => handleDownload(document.id)}
                        className="p-2 text-circuit-faint hover:text-circuit-text"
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
                            className="p-2 text-amber-300 hover:text-amber-200"
                            title="Archive"
                            aria-label={`Archive ${document.original_filename}`}
                          >
                            <Archive className="h-4 w-4" aria-hidden="true" />
                          </button>
                        ) : null}
                      <button
                        type="button"
                        onClick={() => setDeleteConfirm(document.id)}
                        className="p-2 text-circuit-faint hover:text-red-300"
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
        <div className="mt-4 flex items-center gap-3 rounded-lg border border-circuit-border/60 bg-circuit-void/40 p-3">
          <span className="text-sm text-circuit-text">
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
          <Button variant="ghost" size="sm" onClick={() => setDeleteConfirm(null)}>Cancel</Button>
        </div>
      )}
    </Card>
  );
}
