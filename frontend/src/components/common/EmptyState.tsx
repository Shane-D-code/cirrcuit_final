import type { LucideIcon } from 'lucide-react';
import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

interface EmptyStateProps {
  icon?: LucideIcon;
  title: string;
  description: string;
  action?: ReactNode;
  /** Icon accent colour keyed to the circuit palette. */
  color?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
  compact?: boolean;
  className?: string;
}

export function EmptyState({
  icon: Icon,
  title,
  description,
  action,
  color = 'sage',
  compact = false,
  className,
}: EmptyStateProps) {
  return (
    <div
      className={cn(
        'flex flex-col items-center justify-center rounded-xl border border-dashed border-circuit-border/80 bg-circuit-card px-6 text-center',
        compact ? 'py-8' : 'py-14',
        className,
      )}
    >
      {Icon ? (
        <span className={`flex h-10 w-10 items-center justify-center rounded-full border border-circuit-${color} bg-circuit-${color}-light text-circuit-${color}-dark`}>
          <Icon className="h-5 w-5" aria-hidden="true" />
        </span>
      ) : null}
      <h3 className="mt-3 text-sm font-semibold text-circuit-text">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm leading-relaxed text-circuit-secondary">{description}</p>
      {action ? <div className="mt-4">{action}</div> : null}
    </div>
  );
}
