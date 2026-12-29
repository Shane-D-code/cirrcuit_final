import { Upload, type LucideIcon } from 'lucide-react';
import { useCallback, useState } from 'react';
import { cn } from '@/utils/cn';
import { UPLOAD_ACCEPT, MAX_FILE_SIZES, formatForFile } from '@/types/ingestion';

interface UploadZoneProps {
  onFiles: (files: File[]) => void;
  accept?: string;
  maxSizeMB?: number;
  icon?: LucideIcon;
  disabled?: boolean;
  className?: string;
}

const DEFAULT_ACCEPT = UPLOAD_ACCEPT;

function validateFile(
  file: File,
  maxSizeMB?: number,
): boolean {
  const format = formatForFile(file);
  if (!format) return false;
  const limit = maxSizeMB ?? MAX_FILE_SIZES[format as keyof typeof MAX_FILE_SIZES];
  return file.size <= limit;
}

export function UploadZone({
  onFiles,
  accept = DEFAULT_ACCEPT,
  maxSizeMB,
  icon: Icon = Upload,
  disabled = false,
  className,
}: UploadZoneProps) {
  const [dragActive, setDragActive] = useState(false);

  const handleDrop = useCallback(
    (event: React.DragEvent) => {
      event.preventDefault();
      setDragActive(false);
      if (disabled) return;
      const files = Array.from(event.dataTransfer.files).filter((file) =>
        validateFile(file, maxSizeMB),
      );
      if (files.length) onFiles(files);
    },
    [disabled, onFiles, maxSizeMB],
  );

  const handleDragOver = useCallback((event: React.DragEvent) => {
    event.preventDefault();
    setDragActive(true);
  }, []);

  const handleDragLeave = useCallback(() => {
    setDragActive(false);
  }, []);

  const handleFileInput = useCallback(
    (event: React.ChangeEvent<HTMLInputElement>) => {
      if (disabled) return;
      const files = Array.from((event.target as HTMLInputElement).files ?? []).filter(
        validateFile,
      );
      if (files.length) onFiles(files);
      event.target.value = '';
    },
    [disabled, onFiles],
  );

  return (
    <div
      onDrop={handleDrop}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      className={cn(
        'relative flex flex-col items-center justify-center rounded-lg border-2 border-dashed px-6 py-8 text-center transition-colors duration-200',
        dragActive
          ? 'border-circuit-primary bg-circuit-accent/05'
          : 'border-circuit-border bg-transparent hover:border-circuit-primary hover:bg-circuit-accent/05',
        disabled ? 'opacity-60 pointer-events-none' : '',
        className,
      )}
    >
      <input
        type="file"
        multiple
        accept={accept}
        onChange={handleFileInput}
        className="sr-only"
        aria-label="Upload document"
      />
      <button
        type="button"
        onClick={() => {
          const input = document.querySelector<HTMLInputElement>(
            'input[type="file"][aria-label="Upload document"]',
          );
          input?.click();
        }}
        disabled={disabled}
        className="flex flex-col items-center gap-2 opacity-0 cursor-pointer"
        aria-hidden="true"
      >
        <Icon className="h-6 w-6 text-circuit-secondary" aria-hidden="true" />
        <span>Select files</span>
      </button>

      <div className="mt-4 flex flex-col items-center gap-1">
        <Icon className="h-6 w-6 text-circuit-secondary" aria-hidden="true" />
        <p className="text-sm font-medium text-circuit-text">
          Drag and drop documents here
        </p>
        <p className="text-xs text-circuit-secondary max-w-sm">
          Supported formats: {accept}.{' '}
          {maxSizeMB ? `Maximum ${maxSizeMB} MB per file.` : null}
        </p>
      </div>
    </div>
  );
}
