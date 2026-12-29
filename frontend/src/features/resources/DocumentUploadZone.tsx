import {
  CloudUpload,
  FileUp,
  AlertCircle,
  CheckCircle2,
  FileText,
  HardDrive,
  Copy,
  Lock,
} from 'lucide-react';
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

interface DocumentUploadZoneProps {
  onDocumentUploaded: (response: DocumentUploadResponse) => void;
}

const MAX_FILES = 10;

const FORMAT_SUMMARY = Object.keys(FORMAT_LABELS).join(', ');

const SIZE_LIMIT_SUMMARY = (
  Object.entries(MAX_FILE_SIZES) as Array<[string, number]>
)
  .map(([format, bytes]) => `${format} ${Math.round(bytes / (1024 * 1024))} MB`)
  .join(' · ');

const INFO_CARDS = [
  {
    icon: FileText,
    title: 'Supported formats',
    description: `${FORMAT_SUMMARY} files.`,
  },
  {
    icon: HardDrive,
    title: 'File size limits',
    description: `${SIZE_LIMIT_SUMMARY}.`,
  },
  {
    icon: Copy,
    title: 'Duplicate detection',
    description: 'Identical files are matched by checksum and never stored twice.',
  },
  {
    icon: Lock,
    title: 'Privacy',
    description: 'Only your organisation can access its documents. Storage paths hide original file names.',
  },
];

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
    [metadata, formatError, onDocumentUploaded]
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

  const retryFile = useCallback(
    (file: File) => {
      setFiles((current) =>
        current.map((item) =>
          item.file === file
            ? { ...item, status: 'idle', progress: 0, error: undefined }
            : item
        )
      );
      uploadFile(file);
    },
    [uploadFile]
  );

  const hasPending = files.some((item) => item.status === 'idle');
  const hasUploading = files.some((item) => item.status === 'uploading');
  const hasFailed = files.some((item) => item.status === 'failed');

  return (
    <div className="relative overflow-hidden">
      <div className="pointer-events-none absolute inset-0 surface-grid opacity-40" />
      <div className="relative space-y-4 p-4">
        <div className="flex items-start gap-3">
          <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface text-circuit-primary">
            <CloudUpload className="h-5 w-5" aria-hidden="true" />
          </span>
          <div className="min-w-0">
            <h3 className="text-sm font-semibold tracking-tight text-circuit-text">
              Upload industrial documents
            </h3>
            <p className="mt-1 text-xs leading-relaxed text-circuit-secondary">
              Upload PDF, DOCX, XLSX or CSV files. Originals are stored securely and
              registered for ingestion processing.
            </p>
          </div>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2">
          {INFO_CARDS.map(({ icon: Icon, title, description }) => (
            <div
              key={title}
              className="min-w-0 rounded-lg border border-circuit-border/70 bg-circuit-surface/60 p-2 sm:p-3"
            >
              <div className="flex items-start gap-1.5">
                <Icon
                  className="mt-0.5 h-3 w-3 shrink-0 text-circuit-primary"
                  aria-hidden="true"
                />
                <p className="min-w-0 break-words text-[10px] sm:text-[11px] font-semibold uppercase leading-snug tracking-wide text-circuit-text">
                  {title}
                </p>
              </div>
              <p className="mt-1 sm:mt-1.5 break-words text-xs sm:text-[11px] leading-relaxed text-circuit-secondary">
                {description}
              </p>
            </div>
          ))}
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
            rounded-lg border-2 border-dashed transition-colors duration-200
            px-4 py-5 text-center
            ${
              isDragActive
                ? 'border-circuit-sage bg-circuit-sage-light'
                : 'border-circuit-border/80 bg-circuit-surface/50 hover:border-circuit-sage/30'
            }
          `}
        >
          <CloudUpload
            className="mx-auto h-5 w-5 text-circuit-secondary"
            aria-hidden="true"
          />
          <p className="mt-2 text-sm font-medium text-circuit-text">Drag files here</p>
          <p className="mt-0.5 text-xs text-circuit-secondary">
            or choose files from your computer
          </p>
          <input
            id="file-picker"
            type="file"
            accept={UPLOAD_ACCEPT}
            multiple
            onChange={handleFileInput}
            className="sr-only"
            aria-label="Choose files"
          />
          <label
            htmlFor="file-picker"
            className="mt-3 inline-flex cursor-pointer items-center gap-1.5 rounded-md border border-circuit-border bg-circuit-surface px-3 py-1.5 text-xs font-medium text-circuit-text shadow-sm transition-colors hover:bg-circuit-surface-hover focus-within:ring-2 focus-within:ring-circuit-primary/40 focus-within:ring-offset-2 focus-within:ring-offset-circuit-card"
          >
            <FileUp className="h-3.5 w-3.5" aria-hidden="true" />
            Choose files
          </label>
          <p className="mt-2 text-[11px] text-circuit-secondary">
            Up to {MAX_FILES} files per batch.
          </p>
        </div>

        <div className="grid gap-2">
          <input
            id="document-category"
            name="document_category"
            aria-label="Document category (optional)"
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
            aria-label="Description (optional)"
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
            aria-label="Source reference (optional)"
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

        {batchError && <Alert variant="error">{batchError}</Alert>}

        {files.length > 0 && (
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <span className="text-sm font-medium text-circuit-text">
                {files.length} file{files.length > 1 ? 's' : ''} selected
              </span>
              <div className="flex flex-wrap items-center gap-2">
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
                  size="sm"
                  disabled={!hasPending || hasUploading}
                  onClick={handleStartUpload}
                >
                  Start upload
                </Button>
              </div>
            </div>
            <ul className="space-y-2">
              {files.map((item) => (
                <li key={`${item.file.name}-${item.file.size}`} className="min-w-0">
                  <div className="flex min-w-0 items-center gap-2 rounded-lg border border-circuit-border/60 bg-circuit-surface/50 p-2.5">
                    <div className="flex min-w-0 flex-1 items-center gap-2">
                      {item.status === 'uploading' ? (
                        <span
                          className="h-4 w-4 shrink-0 border-2 border-circuit-sage border-t-transparent rounded-full animate-spin"
                          aria-hidden="true"
                        />
                      ) : item.status === 'completed' ? (
                        <CheckCircle2 className="h-4 w-4 shrink-0 text-circuit-success" aria-hidden="true" />
                      ) : item.status === 'failed' ? (
                        <AlertCircle className="h-4 w-4 shrink-0 text-circuit-error" aria-hidden="true" />
                      ) : (
                        <FileUp className="h-4 w-4 shrink-0 text-circuit-secondary" aria-hidden="true" />
                      )}
                      <span className="min-w-0 flex-1 truncate text-sm text-circuit-text">
                        {item.file.name}
                      </span>
                      <span className="shrink-0 text-[10px] font-mono text-circuit-secondary">
                        {formatBytes(item.file.size)}
                      </span>
                    </div>
                    <Button
                      variant="ghost"
                      size="sm"
                      className="shrink-0 px-2"
                      onClick={() => removeFile(item.file)}
                      aria-label={`Remove ${item.file.name}`}
                    >
                      ×
                    </Button>
                  </div>
                  {item.status !== 'idle' && (
                    <div className="mt-1 flex w-full items-center gap-2">
                      <div className="flex-1 h-1.5 rounded-full border border-circuit-border/40 bg-circuit-surface">
                        <div
                          className="h-full rounded-full bg-circuit-sage"
                          style={{ width: `${item.progress}%` }}
                        />
                      </div>
                      <span className="text-[10px] font-mono text-circuit-secondary">
                        {item.progress}%
                      </span>
                    </div>
                  )}
                  {item.error && (
                    <Alert variant="error" className="mt-2 text-xs">
                      {item.error}
                    </Alert>
                  )}
                  {item.status === 'completed' && item.response && (
                    <>
                      <div className="mt-2 flex items-start gap-2 text-xs text-circuit-success">
                        <CheckCircle2 className="mt-0.5 h-3 w-3 shrink-0" aria-hidden="true" />
                        <span className="min-w-0 break-words">
                          Registered as {item.response.filename} (checksum:{' '}
                          {item.response.checksum.slice(0, 12)}…)
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-circuit-secondary">
                        Processing status: {item.response.processing_status}
                      </div>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
