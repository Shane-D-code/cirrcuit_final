import { ArrowUpRight, Building2, FileCheck2, Layers } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '@/components/ui/Card';

const ACTIONS = [
  {
    to: '/settings',
    icon: Building2,
    title: 'Complete organisation profile',
    description: 'Add industry, country and description context for your workspace.',
  },
  {
    to: '/resources',
    icon: Layers,
    title: 'Resource Discovery',
    description: 'Open the planned resource registry module and its Batch 01 boundary.',
  },
  {
    to: '/passports',
    icon: FileCheck2,
    title: 'Material Passports',
    description: 'Review the planned traceability and chain-of-custody module.',
  },
];

export function QuickActions() {
  return (
    <Card className="p-5 sm:p-6">
      <p className="eyebrow">Quick actions</p>
      <h2 className="mt-2 text-sm font-semibold text-circuit-text">Move your workspace forward</h2>
      <div className="mt-4 space-y-2">
        {ACTIONS.map((action) => {
          const Icon = action.icon;
          return (
            <Link
              key={action.to}
              to={action.to}
              className="group flex items-start gap-3 rounded-lg border border-circuit-border/70 bg-circuit-void/25 px-3.5 py-3 transition-colors hover:border-circuit-emerald/35 hover:bg-circuit-emerald/[0.045] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40"
            >
              <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-circuit-border-strong bg-circuit-raised text-circuit-muted transition-colors group-hover:text-circuit-lime">
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center justify-between gap-2 text-sm font-medium text-circuit-text">
                  {action.title}
                  <ArrowUpRight
                    className="h-3.5 w-3.5 shrink-0 text-circuit-faint transition-colors group-hover:text-circuit-lime"
                    aria-hidden="true"
                  />
                </span>
                <span className="mt-1 block text-xs leading-relaxed text-circuit-muted">
                  {action.description}
                </span>
              </span>
            </Link>
          );
        })}
      </div>
    </Card>
  );
}
