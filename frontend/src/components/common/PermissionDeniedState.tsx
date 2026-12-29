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
        'flex flex-col items-center justify-center border-circuit-amber/30 bg-circuit-surface px-6 py-10 text-center',
        className,
      )}
    >
      <div className="flex h-11 w-11 items-center justify-center rounded border border-circuit-amber/30 bg-circuit-amber-light text-circuit-amber-dark mb-3">
        <ShieldAlert className="h-5 w-5" aria-hidden="true" />
      </div>
      <h3 className="text-base font-semibold text-circuit-text">{title}</h3>
      <p className="mt-1.5 text-sm text-circuit-muted max-w-md">{description}</p>
      {requiredRole ? (
        <p className="mt-3 font-mono text-[10px] uppercase tracking-[0.18em] text-circuit-muted">
          Required role: {requiredRole}
        </p>
      ) : null}
    </Card>
  );
}
