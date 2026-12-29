import { Loader2 } from 'lucide-react';
import { cn } from '@/utils/cn';

interface LoadingStateProps {
  label?: string;
  fullPage?: boolean;
  className?: string;
}

export function LoadingState({
  label = 'Loading…',
  fullPage = false,
  className,
}: LoadingStateProps) {
  return (
    <div
      role="status"
      aria-live="polite"
      className={cn(
        'flex flex-col items-center justify-center gap-3 text-sm text-circuit-secondary',
        fullPage ? 'min-h-screen bg-circuit-bg' : 'py-14',
        className,
      )}
    >
      <Loader2 className="h-5 w-5 animate-spin text-circuit-primary" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

/**
 * LoadingSkeleton — animated placeholder pulse for inline content.
 */
export function LoadingSkeleton({
  className,
  height = '1rem',
  width = '100%',
}: {
  className?: string;
  height?: string;
  width?: string;
}) {
  return (
    <div
      className={cn(
        'h-full w-full rounded-md bg-[linear-gradient(90deg,#F0EFE5_25%,#EDEBE0_50%,#F0EFE5_75%)] bg-[length:200%_100%] animate-[pulseSoft_2s_cubic-bezier(0.4,0,0.6,1)_infinite]',
        `h-${height.replace(/[^0-9.]/g,'') === height ? height : 'auto'}`,
        className,
      )}
      style={{ height, width }}
      aria-hidden="true"
    />
  );
}
