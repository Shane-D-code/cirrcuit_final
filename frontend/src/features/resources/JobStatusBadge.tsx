import { type IngestionJobStatus, type ProcessingStatus } from '@/types/ingestion';
import { Badge } from '@/components/ui/Badge';

type StatusVariant = 'neutral' | 'emerald' | 'lime' | 'cyan' | 'amber' | 'danger';

function statusVariant(
  status: ProcessingStatus | IngestionJobStatus | undefined
): StatusVariant {
  switch (status) {
    case 'COMPLETED':
      return 'emerald';
    case 'QUEUED':
    case 'PROCESSING':
      return 'cyan';
    case 'UPLOADED':
      return 'neutral';
    case 'PARTIAL':
      return 'amber';
    case 'FAILED':
      return 'danger';
    default:
      return 'neutral';
  }
}

function statusLabel(
  status: ProcessingStatus | IngestionJobStatus | undefined
): string {
  switch (status) {
    case 'UPLOADED':
      return 'Uploaded';
    case 'QUEUED':
      return 'Queued';
    case 'PROCESSING':
      return 'Processing';
    case 'COMPLETED':
      return 'Completed';
    case 'PARTIAL':
      return 'Partially processed';
    case 'FAILED':
      return 'Failed';
    case 'CANCELLED':
      return 'Cancelled';
    default:
      return 'Unknown';
  }
}

interface JobStatusBadgeProps {
  status: ProcessingStatus | IngestionJobStatus | undefined;
  className?: string;
}

export function JobStatusBadge({
  status,
  className,
}: JobStatusBadgeProps) {
  return (
    <Badge variant={statusVariant(status)} className={className}>
      {statusLabel(status)}
    </Badge>
  );
}
