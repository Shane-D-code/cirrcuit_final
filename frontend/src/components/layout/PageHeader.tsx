import type { ReactNode } from 'react';
import { cn } from '@/utils/cn';

interface PageHeaderProps {
  title: string;
  description?: string;
  breadcrumb?: ReactNode;
  actions?: ReactNode;
  className?: string;
  eyebrow?: string;
  /** Optional monospace corner metadata sourced from real records (e.g. coordinates, IDs). */
  meta?: string;
  /** Accent colour for the section rule: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta' */
  accent?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
}

export function PageHeader({
  title,
  description,
  breadcrumb,
  actions,
  className,
  eyebrow,
  meta,
  accent = 'sage',
}: PageHeaderProps) {
  const accentMap: Record<string, string> = {
    sage: 'bg-circuit-sage',
    pink: 'bg-circuit-pink',
    cyan: 'bg-circuit-cyan',
    amber: 'bg-circuit-amber',
    'dusty-blue': 'bg-circuit-dusty-blue',
    terracotta: 'bg-circuit-terracotta',
  };

  return (
    <div
      className={cn(
        'relative border-b border-circuit-border pb-6 pt-1',
        className,
      )}
    >
      <div className="flex flex-wrap items-center justify-between gap-2 mb-3">
        <div>{breadcrumb}</div>
        {meta ? (
          <span className="font-mono text-[10px] uppercase tracking-[0.2em] text-circuit-secondary">
            {meta}
          </span>
        ) : null}
      </div>

      <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
        <div className="flex flex-col gap-2 min-w-0">
          {eyebrow ? (
            <div className="space-y-1">
              <p className="eyebrow">{eyebrow}</p>
              <span className={`section-rule-${accent} ${accentMap[accent]}`} aria-hidden="true" />
            </div>
          ) : null}
          <h1 className="font-display text-3xl sm:text-4xl uppercase tracking-[0.02em] text-circuit-text leading-[1.05]">
            {title}
          </h1>
          {description ? (
            <p className="mt-2 text-sm leading-relaxed text-circuit-secondary max-w-2xl">
              {description}
            </p>
          ) : null}
        </div>
        {actions ? (
          <div className="flex flex-wrap items-center gap-2 shrink-0">{actions}</div>
        ) : null}
      </div>
    </div>
  );
}
