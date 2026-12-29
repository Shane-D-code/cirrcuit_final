import { ChevronDown, Filter, type LucideIcon } from 'lucide-react';
import { useState } from 'react';
import { cn } from '@/utils/cn';

interface FilterPanelProps {
  title?: string;
  icon?: LucideIcon;
  children: React.ReactNode;
  className?: string;
}

export function FilterPanel({
  title = 'Filters',
  icon: Icon = Filter,
  children,
  className,
}: FilterPanelProps) {
  const [open, setOpen] = useState(true);

  return (
    <div className={cn('rounded-lg border border-circuit-border bg-circuit-surface', className)}>
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-controls="filter-panel-content"
        className="flex w-full items-center gap-2 rounded-none border-none bg-transparent px-4 py-3 text-left text-sm font-medium text-circuit-text transition-colors hover:bg-circuit-bg/60 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-primary/40"
      >
        <Icon className="h-4 w-4 shrink-0 text-circuit-secondary" aria-hidden="true" />
        <span className="font-medium">{title}</span>
        <ChevronDown
          className={`h-3.5 w-3.5 shrink-0 transition-transform text-circuit-secondary ${open ? 'rotate-180' : ''}`}
          aria-hidden="true"
        />
      </button>
      <div
        id="filter-panel-content"
        className={cn('border-t border-circuit-border/70 px-4 pb-4', open ? '' : 'hidden')}
      >
        {children}
      </div>
    </div>
  );
}

interface FilterFieldProps {
  label: string;
  children: React.ReactNode;
  className?: string;
}

export function FilterField({ label, children, className }: FilterFieldProps) {
  return (
    <div className={cn('space-y-1', className)}>
      <label className="text-[10px] font-mono uppercase tracking-[0.16em] text-circuit-secondary">
        {label}
      </label>
      <div className="text-sm">{children}</div>
    </div>
  );
}
