import { CircleDot, type LucideIcon } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';

interface ModulePlaceholderProps {
  moduleName: string;
  icon: LucideIcon;
  description: string;
  plannedCapabilities: string[];
  boundaryNote: string;
}

export function ModulePlaceholder({
  moduleName,
  icon: Icon,
  description,
  plannedCapabilities,
  boundaryNote,
}: ModulePlaceholderProps) {
  return (
    <div className="space-y-6">
      <Card className="relative overflow-hidden p-6 sm:p-8">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-40" />
        <div className="pointer-events-none absolute -right-24 -top-24 h-64 w-64 rounded-full bg-circuit-emerald/10 blur-3xl" />
        <div className="relative max-w-3xl">
          <div className="flex flex-wrap items-center gap-3">
            <Badge variant="cyan">Planned module</Badge>
            <span className="font-mono text-[11px] uppercase tracking-[0.16em] text-circuit-faint">
              Not implemented in Batch 01
            </span>
          </div>
          <div className="mt-6 flex items-start gap-4">
            <span className="flex h-12 w-12 shrink-0 items-center justify-center rounded-xl border border-circuit-emerald/25 bg-circuit-emerald/10 text-emerald-300">
              <Icon className="h-5 w-5" aria-hidden="true" />
            </span>
            <div>
              <h2 className="text-xl font-semibold tracking-tight text-circuit-text sm:text-2xl">
                {moduleName} is not active yet
              </h2>
              <p className="mt-2 text-sm leading-relaxed text-circuit-muted">{description}</p>
            </div>
          </div>
        </div>
      </Card>

      <div className="grid gap-6 lg:grid-cols-[1.25fr_0.75fr]">
        <Card className="p-6">
          <p className="eyebrow">Planned capabilities</p>
          <h3 className="mt-2 text-base font-semibold text-circuit-text">
            What this module will own
          </h3>
          <ul className="mt-5 space-y-3">
            {plannedCapabilities.map((capability) => (
              <li key={capability} className="flex items-start gap-3 text-sm text-circuit-muted">
                <CircleDot className="mt-0.5 h-4 w-4 shrink-0 text-circuit-emerald" aria-hidden="true" />
                <span>{capability}</span>
              </li>
            ))}
          </ul>
        </Card>

        <Card className="border-circuit-cyan/15 bg-circuit-cyan/[0.025] p-6">
          <p className="eyebrow text-cyan-300/80">Current boundary</p>
          <h3 className="mt-2 text-base font-semibold text-circuit-text">No simulated results</h3>
          <p className="mt-3 text-sm leading-relaxed text-circuit-muted">{boundaryNote}</p>
          <p className="mt-4 border-t border-circuit-border pt-4 text-xs leading-relaxed text-circuit-faint">
            Batch 01 intentionally delivers identity, organisation isolation, audit foundations and
            the application shell. This page will be replaced when its domain module is built.
          </p>
        </Card>
      </div>
    </div>
  );
}
