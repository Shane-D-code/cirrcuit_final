import { TriangleAlert } from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';

interface ErrorStateProps {
  title?: string;
  message: string;
  onRetry?: () => void;
  compact?: boolean;
  className?: string;
}

export function ErrorState({
  title = 'Something went wrong',
  message,
  onRetry,
  compact = false,
  className,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className={cn(
        'flex flex-col items-center justify-center rounded-xl border border-circuit-danger/25 bg-circuit-danger/[0.05] px-6 text-center',
        compact ? 'py-8' : 'py-14',
        className,
      )}
    >
      <span className="flex h-10 w-10 items-center justify-center rounded-full border border-circuit-danger/30 bg-circuit-danger/10 text-red-300">
        <TriangleAlert className="h-5 w-5" aria-hidden="true" />
      </span>
      <h3 className="mt-4 text-sm font-semibold text-circuit-text">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-circuit-muted">{message}</p>
      {onRetry ? (
        <Button variant="secondary" size="sm" className="mt-4" onClick={onRetry}>
          Try again
        </Button>
      ) : null}
    </div>
  );
}
