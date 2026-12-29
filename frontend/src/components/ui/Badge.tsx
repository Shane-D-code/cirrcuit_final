import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

export type BadgeVariant = 
  | 'neutral' 
  | 'sage' 
  | 'pink' 
  | 'cyan' 
  | 'amber' 
  | 'dusty-blue'
  | 'terracotta'
  | 'success' 
  | 'warning' 
  | 'error'
  | 'emerald'
  | 'green'
  | 'lime'
  | 'danger'
  | 'indigo'
  | 'muted';

interface BadgeProps {
  children: ReactNode;
  variant?: BadgeVariant;
  className?: string;
  icon?: ReactNode;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  neutral: 'badge-neutral',
  sage: 'badge-sage',
  pink: 'badge-pink',
  cyan: 'badge-cyan',
  amber: 'badge-amber',
  'dusty-blue': 'badge-dusty-blue',
  terracotta: 'badge-terracotta',
  success: 'badge-success',
  emerald: 'badge-success',
  green: 'badge-success',
  lime: 'badge-success',
  warning: 'badge-warning',
  error: 'badge-error',
  danger: 'badge-error',
  indigo: 'badge-info',
  muted: 'badge-neutral',
};

export function Badge({ children, variant = 'neutral', className, icon }: BadgeProps) {
  return (
    <span className={cn('badge-base', VARIANT_CLASSES[variant], className)}>
      {icon && <span className="shrink-0" aria-hidden="true">{icon}</span>}
      {children}
    </span>
  );
}
