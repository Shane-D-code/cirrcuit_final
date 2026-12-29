import { Check, type LucideIcon } from 'lucide-react';
import { cn } from '@/utils/cn';

export interface StepItem {
  label: string;
  description?: string;
  status: 'pending' | 'active' | 'completed';
  icon?: LucideIcon;
}

interface StepperProps {
  steps: StepItem[];
  className?: string;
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
        return (
          <li
            key={step.label}
            className={cn(
              'relative flex flex-col justify-between rounded-lg border p-4 transition-colors duration-150',
              isCompleted
                ? 'border-circuit-accent/50 bg-circuit-accent/5'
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
                    ? 'bg-circuit-accent text-circuit-surface'
                    : isActive
                    ? 'bg-circuit-primary text-circuit-surface'
                    : 'border border-circuit-border bg-circuit-surface text-circuit-secondary',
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
                    ? 'text-circuit-accent'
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
