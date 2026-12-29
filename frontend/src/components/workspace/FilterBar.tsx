import { Search, X } from 'lucide-react';
import { cn } from '@/utils/cn';

export interface FilterOption {
  label: string;
  value: string;
}

export interface FilterSelectConfig {
  id: string;
  label: string;
  value: string;
  onChange: (value: string) => void;
  options: FilterOption[];
  placeholder?: string;
}

interface FilterBarProps {
  search?: string;
  onSearchChange?: (value: string) => void;
  searchPlaceholder?: string;
  selects?: FilterSelectConfig[];
  onReset?: () => void;
  actions?: React.ReactNode;
  className?: string;
}

export function FilterBar({
  search,
  onSearchChange,
  searchPlaceholder = 'Search records…',
  selects = [],
  onReset,
  actions,
  className,
}: FilterBarProps) {
  const hasActiveFilters =
    Boolean(search && search.trim()) || selects.some((s) => Boolean(s.value));

  return (
    <div
      className={cn(
        'flex flex-col gap-3 rounded-lg border border-circuit-border bg-circuit-surface p-3 sm:flex-row sm:flex-wrap sm:items-center sm:justify-between',
        className,
      )}
    >
      <div className="flex flex-1 flex-wrap items-center gap-2.5">
        {onSearchChange ? (
          <div className="relative min-w-[200px] flex-1 sm:max-w-xs">
            <Search
              className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-circuit-secondary"
              aria-hidden="true"
            />
            <input
              type="search"
              value={search ?? ''}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder={searchPlaceholder}
              aria-label={searchPlaceholder}
              className="field-input pl-8 py-1.5 text-sm"
            />
          </div>
        ) : null}

        {selects.map((select) => (
          <div key={select.id} className="min-w-[140px]">
            <label htmlFor={select.id} className="sr-only">
              {select.label}
            </label>
            <select
              id={select.id}
              value={select.value}
              onChange={(e) => select.onChange(e.target.value)}
              className="field-select py-1.5 text-sm"
            >
              <option value="">{select.placeholder ?? `All ${select.label}`}</option>
              {select.options.map((opt) => (
                <option key={opt.value} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
        ))}

        {hasActiveFilters && onReset ? (
          <button
            type="button"
            onClick={onReset}
            className="inline-flex items-center gap-1 rounded-lg border border-circuit-border bg-circuit-bg px-2.5 py-1.5 font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary hover:border-circuit-primary hover:text-circuit-primary"
          >
            <X className="h-3 w-3" aria-hidden="true" />
            Clear
          </button>
        ) : null}
      </div>

      {actions ? <div className="flex items-center gap-2 shrink-0">{actions}</div> : null}
    </div>
  );
}
