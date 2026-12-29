import type { LucideIcon } from 'lucide-react';
import { Card } from '@/components/ui/Card';

interface MetricCardProps {
  label: string;
  icon: LucideIcon;
  emptyMessage: string;
  color?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
}

export function MetricCard({ label, icon: Icon, emptyMessage, color = 'sage' }: MetricCardProps) {
  return (
    <Card className="relative overflow-hidden p-5" aria-label={`${label}: no data yet`}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="font-mono text-[10px] font-medium uppercase tracking-[0.16em] text-circuit-muted">
            {label}
          </p>
          <p className="mt-3 text-2xl font-semibold tracking-tight text-circuit-secondary/40" aria-hidden="true">
            —
          </p>
        </div>
        <span className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-circuit-${color} bg-circuit-${color}-light text-circuit-${color}-dark`}>
          <Icon className="h-4 w-4" aria-hidden="true" />
        </span>
      </div>
      <div className="mt-4 border-t border-circuit-border pt-3">
        <div className="flex items-center gap-2">
          <span className="h-1.5 w-1.5 rounded-full bg-circuit-muted" aria-hidden="true" />
          <span className="text-xs font-medium text-circuit-muted">No data yet</span>
        </div>
        <p className="mt-1.5 text-xs leading-relaxed text-circuit-muted">{emptyMessage}</p>
      </div>
    </Card>
  );
}
