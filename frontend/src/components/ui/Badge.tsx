import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

type BadgeVariant = 'neutral' | 'emerald' | 'lime' | 'cyan' | 'amber' | 'danger';

interface BadgeProps {
  variant?: BadgeVariant;
  children: ReactNode;
  className?: string;
}

const VARIANT_CLASSES: Record<BadgeVariant, string> = {
  neutral: 'border-circuit-border-strong bg-circuit-raised text-circuit-muted',
  emerald: 'border-circuit-emerald/30 bg-circuit-emerald/10 text-emerald-300',
  lime: 'border-circuit-lime/30 bg-circuit-lime/10 text-lime-300',
  cyan: 'border-circuit-cyan/25 bg-circuit-cyan/10 text-cyan-300',
  amber: 'border-circuit-amber/30 bg-circuit-amber/10 text-amber-300',
  danger: 'border-circuit-danger/30 bg-circuit-danger/10 text-red-300',
};

export function Badge({ variant = 'neutral', children, className }: BadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 font-mono text-[10px] font-medium uppercase tracking-[0.12em]',
        VARIANT_CLASSES[variant],
        className,
      )}
    >
      {children}
    </span>
  );
}
