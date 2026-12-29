import type { LucideIcon } from 'lucide-react';
import { ArrowUpRight } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { cn } from '@/utils/cn';

interface MetricCardProps {
  label: string;
  value?: number | string | null;
  icon: LucideIcon;
  unit?: string;
  emptyMessage?: string;
  trend?: { label: string; value: number; positive: boolean };
  to?: string;
  onClick?: () => void;
  /** Icon accent colour keyed to the circuit palette. */
  color?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
  className?: string;
}

export function MetricCard({
  label,
  value,
  icon: Icon,
  unit,
  emptyMessage,
  trend,
  to,
  onClick,
  color = 'sage',
  className,
}: MetricCardProps) {
  const hasData = value != null && value !== '';

  const content = (
    <Card
      aria-label={label}
      className={cn(
        'relative flex h-full flex-col justify-between p-6 transition-colors duration-150',
        (to || onClick) && 'hover:border-circuit-primary cursor-pointer group',
        className,
      )}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <p className="font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-circuit-secondary truncate">
            {label}
          </p>
          {hasData ? (
            <p className="mt-2 font-display text-3xl tracking-[0.02em] text-circuit-text leading-none">
              {value}
              {unit ? (
                <span className="ml-1 font-mono text-xs uppercase text-circuit-secondary">
                  {unit}
                </span>
              ) : null}
            </p>
          ) : (
            <p className="mt-2 font-display text-3xl tracking-[0.02em] text-circuit-secondary/40 leading-none">
              —
            </p>
          )}
        </div>
        <div className={`flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-circuit-${color} bg-circuit-${color}-light text-circuit-${color}-dark`}>
          <Icon className="h-4 w-4" aria-hidden="true" />
        </div>
      </div>

      {hasData && trend ? (
        <div className="mt-4 flex items-center gap-1.5 border-t border-circuit-border pt-3">
          <span
            className={cn(
              'h-1.5 w-1.5 rounded-full',
              trend.positive ? 'bg-circuit-sage-dark' : 'bg-circuit-error',
            )}
            aria-hidden="true"
          />
          <span
            className={cn(
              'font-mono text-[10px] font-medium uppercase tracking-[0.14em]',
              trend.positive ? 'text-circuit-sage-dark' : 'text-circuit-error',
            )}
          >
            {trend.label} {trend.value}%
          </span>
        </div>
      ) : (
        <div className="mt-4 flex items-center justify-between gap-2 border-t border-circuit-border pt-3">
          <span className="font-mono text-[10px] uppercase tracking-[0.16em] text-circuit-secondary">
            {hasData ? 'Live record' : emptyMessage ?? 'No data yet'}
          </span>
          {(to || onClick) ? (
            <ArrowUpRight
              className="h-3.5 w-3.5 text-circuit-secondary transition-transform duration-150 group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-circuit-primary"
              aria-hidden="true"
            />
          ) : null}
        </div>
      )}
    </Card>
  );

  if (to) {
    return (
      <Link
        to={to}
        className="block h-full rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
      >
        {content}
      </Link>
    );
  }

  if (onClick) {
    return (
      <button
        type="button"
        onClick={onClick}
        className="block h-full w-full text-left rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
      >
        {content}
      </button>
    );
  }

  return content;
}
