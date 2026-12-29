import type { LucideIcon } from 'lucide-react';
import { ChevronDown, ChevronUp, Loader2 } from 'lucide-react';
import { useMemo, useState } from 'react';
import { Button } from '@/components/ui/Button';
import { cn } from '@/utils/cn';

interface SortState {
  id: string;
  desc: boolean;
}

interface DataTableProps<TData> {
  columns: Array<{
    key: string;
    label: string;
    sortable?: boolean;
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    render?: (value: unknown, row: any) => React.ReactNode;
  }>;
  data: TData[];
  getRowKey?: (row: TData) => string;
  onRowClick?: (row: TData) => void;
  isLoading?: boolean;
  emptyTitle?: string;
  emptyDescription?: string;
  emptyIcon?: LucideIcon;
  defaultPageSize?: number;
  className?: string;
}

export function DataTable<TData>({
  columns,
  data,
  getRowKey = (row: unknown) => String((row as Record<string, unknown>).id ?? Math.random()),
  onRowClick,
  isLoading = false,
  emptyTitle = 'No records found',
  emptyDescription = 'There are no records matching your criteria.',
  emptyIcon,
  defaultPageSize = 25,
  className,
}: DataTableProps<TData>) {
  const [pageIndex, setPageIndex] = useState(0);
  const [pageSize] = useState(defaultPageSize);
  const [sorting, setSorting] = useState<SortState | null>(null);
  const EmptyIconComponent = emptyIcon as React.ComponentType<{
    className?: string;
  }>;

  const sortedData = useMemo(() => {
    if (!sorting) return data;
    return [...data].sort((a, b) => {
      const aVal = (a as Record<string, unknown>)[sorting.id];
      const bVal = (b as Record<string, unknown>)[sorting.id];
      if (aVal == null && bVal == null) return 0;
      if (aVal == null) return sorting.desc ? 1 : -1;
      if (bVal == null) return sorting.desc ? -1 : 1;
      if (aVal < bVal) return sorting.desc ? 1 : -1;
      if (aVal > bVal) return sorting.desc ? -1 : 1;
      return 0;
    });
  }, [data, sorting]);

  const pageCount = Math.max(1, Math.ceil(sortedData.length / pageSize));
  const page = sortedData.slice(pageIndex * pageSize, (pageIndex + 1) * pageSize);
  const canPreviousPage = pageIndex > 0;
  const canNextPage = pageIndex < pageCount - 1;

  if (isLoading) {
    return (
      <div className={cn('rounded-lg border border-circuit-border bg-circuit-surface', className)}>
        <div className="p-6 flex items-center gap-2 text-sm text-circuit-secondary">
          <Loader2 className="h-4 w-4 animate-spin text-circuit-primary" aria-hidden="true" />
          <span>Loading records…</span>
        </div>
      </div>
    );
  }

  return (
    <div className={cn('rounded-lg border border-circuit-border bg-circuit-surface overflow-hidden', className)}>
      <div className="overflow-x-auto">
        <table className="w-full text-sm text-circuit-text border-collapse">
          <thead>
            <tr className="border-b border-circuit-border bg-circuit-bg/50">
              {columns.map((column) => (
                <th
                  key={column.key}
                  className={cn(
                    'h-10 px-4 font-mono text-[10px] font-medium uppercase tracking-[0.18em] text-circuit-secondary text-left',
                    column.sortable ? 'cursor-pointer select-none hover:text-circuit-primary' : '',
                  )}
                  onClick={
                    column.sortable
                      ? () => {
                          setSorting((current) => {
                            if (current?.id === column.key) {
                              return { id: column.key, desc: !current.desc };
                            }
                            return { id: column.key, desc: false };
                          });
                        }
                      : undefined
                  }
                >
                  <div className="flex items-center gap-1.5">
                    {column.label}
                    {column.sortable ? (
                      <span className="h-3 w-3 shrink-0 opacity-60">
                        {sorting?.id === column.key &&
                          (sorting.desc ? (
                            <ChevronDown className="h-3 w-3" aria-hidden="true" />
                          ) : (
                            <ChevronUp className="h-3 w-3" aria-hidden="true" />
                          ))}
                      </span>
                    ) : null}
                  </div>
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-circuit-border/60">
            {page.length > 0 ? (
              page.map((row) => (
                <tr
                  key={getRowKey(row)}
                  onClick={onRowClick ? () => onRowClick(row) : undefined}
                  onKeyDown={
                    onRowClick
                      ? (e) => {
                          if (e.key === 'Enter' || e.key === ' ') {
                            e.preventDefault();
                            onRowClick(row);
                          }
                        }
                      : undefined
                  }
                  tabIndex={onRowClick ? 0 : undefined}
                  className={cn(
                    'transition-colors duration-150',
                    onRowClick
                      ? 'cursor-pointer hover:bg-circuit-bg/60 focus-visible:outline-none focus-visible:bg-circuit-bg/80'
                      : 'hover:bg-circuit-bg/40',
                  )}
                >
                  {columns.map((column) => (
                    <td key={column.key} className="px-4 py-3 text-circuit-text align-middle">
                      {column.render ? (
                        column.render(column.key, row)
                      ) : (
                        <span className="break-words">
                          {String((row as Record<string, unknown>)[column.key] ?? '—')}
                        </span>
                      )}
                    </td>
                  ))}
                </tr>
              ))
            ) : (
              <tr>
                <td colSpan={columns.length} className="px-6 py-12 text-center">
                  {emptyIcon ? (
                    <span className="flex h-10 w-10 items-center justify-center rounded-lg border border-circuit-border bg-circuit-bg text-circuit-accent mx-auto mb-3">
                      <EmptyIconComponent className="h-5 w-5" aria-hidden="true" />
                    </span>
                  ) : null}
                  <h3 className="text-sm font-medium text-circuit-text">{emptyTitle}</h3>
                  <p className="mt-1 text-xs text-circuit-secondary max-w-xs mx-auto">
                    {emptyDescription}
                  </p>
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {pageCount > 1 ? (
        <div className="border-t border-circuit-border bg-circuit-bg/50 px-4 py-2.5 flex items-center justify-between gap-2">
          <div className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
            Showing <span className="text-circuit-text">{pageIndex * pageSize + 1}</span>–
            <span className="text-circuit-text">
              {Math.min((pageIndex + 1) * pageSize, sortedData.length)}
            </span>{' '}
            of <span className="text-circuit-text">{sortedData.length}</span>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant="ghost"
              size="sm"
              disabled={!canPreviousPage || isLoading}
              onClick={() => setPageIndex((p) => Math.max(0, p - 1))}
            >
              Previous
            </Button>
            <Button
              variant="ghost"
              size="sm"
              disabled={!canNextPage || isLoading}
              onClick={() => setPageIndex((p) => Math.min(pageCount - 1, p + 1))}
            >
              Next
            </Button>
          </div>
        </div>
      ) : null}
    </div>
  );
}
