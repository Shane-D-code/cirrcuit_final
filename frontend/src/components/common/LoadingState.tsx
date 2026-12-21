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
        'flex flex-col items-center justify-center gap-3 text-sm text-circuit-muted',
        fullPage ? 'min-h-screen bg-circuit-bg' : 'py-14',
        className,
      )}
    >
      <Loader2 className="h-5 w-5 animate-spin text-circuit-emerald" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}
