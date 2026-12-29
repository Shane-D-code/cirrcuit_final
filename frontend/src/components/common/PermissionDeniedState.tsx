import { ShieldAlert } from 'lucide-react';
import { Card } from '@/components/ui/Card';
import { cn } from '@/utils/cn';

interface PermissionDeniedStateProps {
  title?: string;
  description?: string;
  requiredRole?: string;
  className?: string;
}

export function PermissionDeniedState({
  title = 'Permission required',
  description = 'Your current role does not permit this action. Contact your organisation administrator if you need elevated access.',
  requiredRole,
  className,
}: PermissionDeniedStateProps) {
  return (
    <Card
      role="status"
      aria-label={title}
      className={cn(
        'flex flex-col items-center justify-center border-coastal-warning/40 bg-coastal-card px-6 py-10 text-center',
        className,
      )}
    >
      <div className="flex h-11 w-11 items-center justify-center rounded border border-coastal-warning/40 bg-coastal-warning/10 text-coastal-warning mb-3">
        <ShieldAlert className="h-5 w-5" aria-hidden="true" />
      </div>
      <h3 className="text-base font-semibold text-coastal-ink">{title}</h3>
      <p className="mt-1.5 text-sm text-coastal-muted max-w-md">{description}</p>
      {requiredRole ? (
        <p className="mt-3 font-mono text-[10px] uppercase tracking-[0.18em] text-coastal-muted">
          Required role: {requiredRole}
        </p>
      ) : null}
    </Card>
  );
}
