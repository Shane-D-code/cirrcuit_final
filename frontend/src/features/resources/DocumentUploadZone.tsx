import { CloudUpload, FileUp, AlertCircle, CheckCircle2 } from 'lucide-react';
import { useCallback, useRef, useState } from 'react';
import {
  DocumentUploadResponse,
  FORMAT_LABELS,
  formatForFile,
  IngestionFileProgress,
  MAX_FILE_SIZES,
  UPLOAD_ACCEPT,
} from '@/types/ingestion';
import { ingestionService } from '@/services/ingestion.service';
import { getApiError } from '@/utils/apiError';
import { formatBytes } from '@/utils/format';
import { Button } from '@/components/ui/Button';
import { Alert } from '@/components/ui/Alert';
import { Card } from '@/components/ui/Card';

interface DocumentUploadZoneProps {
  onDocumentUploaded: (response: DocumentUploadResponse) => void;
}

const MAX_FILES = 10;

export function DocumentUploadZone({
  onDocumentUploaded,
}: DocumentUploadZoneProps) {
  const [files, setFiles] = useState<IngestionFileProgress[]>([]);
  const [metadata, setMetadata] = useState({
    document_category: '',
    description: '',
    source_reference: '',
  });
  const [batchError, setBatchError] = useState<string | null>(null);
  const dropRef = useRef<HTMLDivElement>(null);
  const [isDragActive, setIsDragActive] = useState(false);

  const formatError = useCallback((error: unknown): string => {
    const apiError = getApiError(error);
    if (apiError.status === 409) {
      return 'This document already exists in your organisation (same checksum).';
    }
    return apiError.message || 'Upload failed.';
  }, []);

  const addFiles = useCallback(
    (newFiles: File[]) => {
      if (newFiles.length === 0) {
        return;
      }
      const available = MAX_FILES - files.length;
      if (newFiles.length > available) {
        setBatchError(`Maximum of ${MAX_FILES} files per upload batch.`);
        return;
      }
      setBatchError(null);
      setFiles((current) => [
        ...current,
        ...newFiles.map((file) => ({
          file,
          status: 'idle' as const,
          progress: 0,
        })),
      ]);
    },
    [files.length]
  );

  const handleDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();
      setIsDragActive(false);
      addFiles(Array.from(event.dataTransfer.files));
    },
    [addFiles]
  );

  const handleFileInput = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      if (!event.target.files) return;
      addFiles(Array.from(event.target.files));
      event.target.value = '';
    },
    [addFiles]
  );

  const uploadFile = useCallback(
    async (file: File) => {
    const format = formatForFile(file);
    if (!format) {
      setFiles((current) =>
        current.map((item) =>
          item.file === file
            ? {
                ...item,
                status: 'failed',
                progress: 0,
                error: 'Unsupported file format. Upload a PDF, DOCX, XLSX or CSV file.',
              }
            : item
        )
      );
      return;
    }

    const maxBytes = MAX_FILE_SIZES[format];
    if (file.size > maxBytes) {
      setFiles((current) =>
        current.map((item) =>
          item.file === file
            ? {
                ...item,
                status: 'failed',
                progress: 0,
                error: `File exceeds ${formatBytes(maxBytes)} limit for ${FORMAT_LABELS[format]}.`,
              }
            : item
        )
      );
      return;
    }

    setFiles((current) =>
      current.map((item) =>
        item.file === file ? { ...item, status: 'uploading', progress: 0 } : item
      )
    );

    try {
      const response = await ingestionService.uploadDocument(
        file,
        {
          document_category: metadata.document_category || undefined,
          description: metadata.description || undefined,
          source_reference: metadata.source_reference || undefined,
        },
        (progress) => {
          setFiles((current) =>
            current.map((item) =>
              item.file === file
                ? { ...item, status: 'uploading', progress }
                : item
            )
          );
        }
      );

      setFiles((current) =>
        current.map((item) =>
          item.file === file
            ? {
                ...item,
                status: 'completed',
                progress: 100,
                documentId: response.document_id,
                jobId: response.processing_job_id,
                response,
              }
            : item
        )
      );
      onDocumentUploaded(response);
    } catch (error) {
      setFiles((current) =>
        current.map((item) =>
          item.file === file
            ? { ...item, status: 'failed', progress: 0, error: formatError(error) }
            : item
        )
      );
    }
  },
  [metadata, formatError, onDocumentUploaded],
  );

  const handleStartUpload = useCallback(() => {
    const pending = files.filter((item) => item.status === 'idle');
    const failed = files.filter((item) => item.status === 'failed');
    const targets = failed.length ? failed : pending;
    targets.forEach((item, index) => {
      setTimeout(() => uploadFile(item.file), index * 300);
    });
  }, [files, uploadFile]);

  const removeFile = useCallback((file: File) => {
    setFiles((current) => current.filter((item) => item.file !== file));
  }, []);

  const retryFile = useCallback((file: File) => {
    setFiles((current) =>
      current.map((item) =>
        item.file === file
          ? { ...item, status: 'idle', progress: 0, error: undefined }
          : item
      )
    );
    uploadFile(file);
  }, [uploadFile]);

  const hasPending = files.some((item) => item.status === 'idle');
  const hasUploading = files.some((item) => item.status === 'uploading');
  const hasFailed = files.some((item) => item.status === 'failed');

  return (
    <Card className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 surface-grid opacity-40" />
      <div className="relative p-6 sm:p-8">
        <div className="flex items-start gap-4">
          <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg border border-circuit-border-strong bg-circuit-raised text-circuit-text">
            <CloudUpload className="h-5 w-5" aria-hidden="true" />
          </div>
          <div>
            <h3 className="text-base font-semibold tracking-tight text-circuit-text">
              Upload industrial documents
            </h3>
            <p className="mt-1 text-sm text-circuit-muted">
              Upload PDF, DOCX, XLSX or CSV files. Originals are stored securely and
              registered for ingestion processing.
            </p>
          </div>
        </div>

        <div className="mt-6 grid grid-cols-1 gap-4 sm:grid-cols-4">
          <div className="border rounded-lg border-circuit-border-strong/60 bg-circuit-void/40 p-4 text-center">
            <p className="eyebrow mb-1">Supported formats</p>
            <p className="text-[11px] leading-relaxed text-circuit-muted">
              {Object.entries(FORMAT_LABELS).map(
                ([format, label]) => (
                  <span key={format} className="block">
                    {label} ({format})
                  </span>
                )
              )}
            </p>
          </div>
          <div className="border rounded-lg border-circuit-border-strong/60 bg-circuit-void/40 p-4 text-center">
            <p className="eyebrow mb-1">Size limits</p>
            <p className="text-[11px] leading-relaxed text-circuit-muted">
              PDF 25 MB&nbsp;·&nbsp;DOCX 20 MB&nbsp;·&nbsp;XLSX 20 MB&nbsp;·&nbsp;CSV 10 MB
            </p>
          </div>
          <div className="border rounded-lg border-circuit-border-strong/60 bg-circuit-void/40 p-4 text-center">
            <p className="eyebrow mb-1">Duplicate detection</p>
            <p className="text-[11px] leading-relaxed text-circuit-muted">
              Identical files within your organisation are detected by checksum and
              are not stored twice.
            </p>
          </div>
          <div className="border rounded-lg border-circuit-border-strong/60 bg-circuit-void/40 p-4 text-center">
            <p className="eyebrow mb-1">Privacy</p>
            <p className="text-[11px] leading-relaxed text-circuit-muted">
              Only your organisation can access its documents. Storage paths never
              expose original file names.
            </p>
          </div>
        </div>

        <div
          ref={dropRef}
          onDragOver={(event) => {
            event.preventDefault();
            setIsDragActive(true);
          }}
          onDragLeave={() => setIsDragActive(false)}
          onDrop={handleDrop}
          className={`
            mt-6 rounded-lg border-2 border-dashed transition-colors duration-200
            p-8 text-center
            ${
              isDragActive
                ? 'border-circuit-emerald bg-circuit-emerald/[0.08]'
                : 'border-circuit-border-strong/60 bg-circuit-void/40 hover:border-circuit-emerald/50'
            }
          `}
        >
          <p className="text-sm text-circuit-faint">Drag files here</p>
          <p className="text-xs text-circuit-faint">— or —</p>
          <label
            htmlFor="file-picker"
            className="mt-3 block cursor-pointer"
          >
            <input
              id="file-picker"
              type="file"
              accept={UPLOAD_ACCEPT}
              multiple
              onChange={handleFileInput}
              className="sr-only"
              aria-label="Choose files"
            />
            <Button variant="secondary" size="sm">
              <FileUp className="h-4 w-4 mr-2" aria-hidden="true" />
              Choose files
            </Button>
          </label>
        </div>

        <div className="mt-6 grid gap-3 sm:grid-cols-3">
          <input
            id="document-category"
            name="document_category"
            value={metadata.document_category}
            onChange={(event) =>
              setMetadata((current) => ({
                ...current,
                document_category: event.target.value,
              }))
            }
            className="field-input"
            placeholder="Document category (optional)"
          />
          <input
            id="description"
            name="description"
            value={metadata.description}
            onChange={(event) =>
              setMetadata((current) => ({
                ...current,
                description: event.target.value,
              }))
            }
            className="field-input"
            placeholder="Description (optional)"
          />
          <input
            id="source-reference"
            name="source_reference"
            value={metadata.source_reference}
            onChange={(event) =>
              setMetadata((current) => ({
                ...current,
                source_reference: event.target.value,
              }))
            }
            className="field-input"
            placeholder="Source reference (optional)"
          />
        </div>

        {batchError && (
          <Alert variant="error" className="mt-4">
            {batchError}
          </Alert>
        )}

        {files.length > 0 && (
          <div className="mt-6 space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-3">
              <span className="text-sm font-medium text-circuit-text">
                {files.length} file{files.length > 1 ? 's' : ''} selected
              </span>
              <Button
                variant="danger"
                size="sm"
                disabled={!hasFailed}
                onClick={() => {
                  files
                    .filter((item) => item.status === 'failed')
                    .forEach((item) => retryFile(item.file));
                }}
              >
                Retry failed
              </Button>
              <Button
                disabled={!hasPending || hasUploading}
                onClick={handleStartUpload}
              >
                Start upload
              </Button>
            </div>
            <ul className="space-y-2">
              {files.map((item) => (
                <li key={`${item.file.name}-${item.file.size}`}>
                  <div className="flex items-center gap-3 rounded-lg border border-circuit-border/60 bg-circuit-void/40 p-3">
                    <div className="flex items-center gap-2 flex-1">
                      {item.status === 'uploading' ? (
                        <span
                          className="h-4 w-4 border-2 border-circuit-emerald border-t-transparent rounded-full animate-spin"
                          aria-hidden="true"
                        />
                      ) : item.status === 'completed' ? (
                        <CheckCircle2 className="h-4 w-4 text-emerald-300" aria-hidden="true" />
                      ) : item.status === 'failed' ? (
                        <AlertCircle className="h-4 w-4 text-red-300" aria-hidden="true" />
                      ) : (
                        <FileUp className="h-4 w-4 text-circuit-faint" aria-hidden="true" />
                      )}
                      <span className="truncate text-sm text-circuit-text">
                        {item.file.name}
                      </span>
                      <span className="text-[10px] font-mono text-circuit-faint">
                        {formatBytes(item.file.size)}
                      </span>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      onClick={() => removeFile(item.file)}
                      aria-label={`Remove ${item.file.name}`}
                    >
                      ×
                    </Button>
                  </div>
                  {item.status !== 'idle' && (
                    <div className="mt-1 flex w-full items-center gap-2">
                      <div className="flex-1 h-1.5 rounded-full border border-circuit-border/40 bg-circuit-void/60">
                        <div
                          className="h-full rounded-full bg-circuit-emerald"
                          style={{ width: `${item.progress}%` }}
                        />
                      </div>
                      <span className="text-[10px] font-mono text-circuit-faint">
                        {item.progress}%
                      </span>
                    </div>
                  )}
                  {item.error && (
                    <Alert variant="error" className="mt-2 text-[11px]">
                      {item.error}
                    </Alert>
                  )}
                  {item.status === 'completed' && item.response && (
                    <div className="mt-2 flex items-center gap-2 text-xs text-emerald-300">
                      <CheckCircle2 className="h-3 w-3" aria-hidden="true" />
                      <span>
                        Registered as {item.response.filename} (checksum:{' '}
                        {item.response.checksum.slice(0, 12)}…
                      </span>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </Card>
  );
}
