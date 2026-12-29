import { ArrowRight, Building2, FileCheck2, Layers } from 'lucide-react';
import { Link } from 'react-router-dom';
import { Card } from '@/components/ui/Card';
import { cn } from '@/utils/cn';

type ActionColour = 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';

const ACTIONS = [
  {
    to: '/account',
    icon: Building2,
    color: 'sage' as ActionColour,
    title: 'Complete organisation profile',
    description: 'Add industry, country and description context for your workspace.',
  },
  {
    to: '/materials',
    icon: Layers,
    color: 'cyan' as ActionColour,
    title: 'Resource Discovery',
    description: 'Open the materials registry and browse canonical material identities.',
  },
  {
    to: '/materials/evidence',
    icon: FileCheck2,
    color: 'pink' as ActionColour,
    title: 'Material Passports',
    description: 'Review traceability and chain-of-custody evidence for your materials.',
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
              className={cn(
                'group flex items-start gap-3 rounded-lg border border-circuit-border/70 bg-circuit-bg px-3.5 py-3 transition-colors',
                `hover:border-circuit-${action.color}/50 hover:bg-circuit-${action.color}/5`,
                'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-offset-2',
                `focus-visible:ring-circuit-${action.color}`,
              )}
            >
              <span className={`mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-md border border-circuit-${action.color} bg-circuit-${action.color}-light text-circuit-${action.color}-dark transition-colors`}>
                <Icon className="h-4 w-4" aria-hidden="true" />
              </span>
              <span className="min-w-0 flex-1">
                <span className="flex items-center justify-between gap-2 text-sm font-medium text-circuit-text">
                  {action.title}
                  <ArrowRight
                    className="h-3.5 w-3.5 shrink-0 text-circuit-muted transition-colors group-hover:text-circuit-text"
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
