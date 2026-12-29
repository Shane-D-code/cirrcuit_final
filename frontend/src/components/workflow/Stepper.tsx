import { Check, type LucideIcon } from 'lucide-react';
import { cn } from '@/utils/cn';

export interface StepItem {
  label: string;
  description?: string;
  status: 'pending' | 'active' | 'completed';
  icon?: LucideIcon;
  /** Pastel marker colour keyed to the circuit palette. */
  color?: 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta';
}

interface StepperProps {
  steps: StepItem[];
  className?: string;
}

const MARKER_CLASSES: Record<
  string,
  { completed: string; active: string; pending: string }
> = {
  sage: {
    completed: 'bg-circuit-sage text-circuit-surface',
    active: 'border border-circuit-sage bg-circuit-surface text-circuit-sage-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
  pink: {
    completed: 'bg-circuit-pink text-circuit-surface',
    active: 'border border-circuit-pink bg-circuit-surface text-circuit-pink-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
  cyan: {
    completed: 'bg-circuit-cyan text-circuit-surface',
    active: 'border border-circuit-cyan bg-circuit-surface text-circuit-cyan-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
  amber: {
    completed: 'bg-circuit-amber text-circuit-surface',
    active: 'border border-circuit-amber bg-circuit-surface text-circuit-amber-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
  'dusty-blue': {
    completed: 'bg-circuit-dusty-blue text-circuit-surface',
    active: 'border border-circuit-dusty-blue bg-circuit-surface text-circuit-dusty-blue-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
  terracotta: {
    completed: 'bg-circuit-terracotta text-circuit-surface',
    active: 'border border-circuit-terracotta bg-circuit-surface text-circuit-terracotta-dark',
    pending: 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
  },
};

function markerFor(color: StepItem['color'] = 'sage') {
  return MARKER_CLASSES[color] ?? MARKER_CLASSES.sage;
}

export function Stepper({ steps, className }: StepperProps) {
  if (steps.length === 0) return null;

  return (
    <ol
      className={cn(
        'grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6',
        className,
      )}
    >
      {steps.map((step, index) => {
        const isCompleted = step.status === 'completed';
        const isActive = step.status === 'active';
        const marker = markerFor(step.color);
        return (
          <li
            key={step.label}
            className={cn(
              'relative flex flex-col justify-between rounded-lg border p-4 transition-colors duration-150',
              isCompleted
                ? 'border-circuit-sage/50 bg-circuit-sage/5'
                : isActive
                ? 'border-circuit-primary bg-circuit-surface'
                : 'border-circuit-border bg-circuit-bg/60',
            )}
          >
            <div className="flex items-center justify-between gap-2 mb-3">
              <span
                className={cn(
                  'inline-flex h-7 w-7 shrink-0 items-center justify-center rounded-lg font-mono text-[11px] font-semibold',
                  isCompleted
                    ? marker.completed
                    : isActive
                    ? marker.active
                    : marker.pending,
                )}
              >
                {isCompleted ? (
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  String(index + 1).padStart(2, '0')
                )}
              </span>
              <span
                className={cn(
                  'font-mono text-[9px] uppercase tracking-[0.18em]',
                  isCompleted
                    ? 'text-circuit-sage-dark'
                    : isActive
                    ? 'text-circuit-primary'
                    : 'text-circuit-secondary',
                )}
              >
                {isCompleted ? 'Done' : isActive ? 'Current' : 'Next'}
              </span>
            </div>
            <div>
              <p className="text-sm font-medium text-circuit-text">{step.label}</p>
              {step.description ? (
                <p className="mt-1 text-xs leading-relaxed text-circuit-secondary">
                  {step.description}
                </p>
              ) : null}
            </div>
          </li>
        );
      })}
    </ol>
  );
}
