import { type LucideIcon } from 'lucide-react';
import { cn } from '@/utils/cn';

interface ActivityEvent {
  id: string;
  label: string;
  actor?: string;
  time?: string;
  icon?: LucideIcon;
  status?: 'completed' | 'pending' | 'review' | 'error';
}

interface ActivityTimelineProps {
  events: ActivityEvent[];
  compact?: boolean;
  className?: string;
}

const STATUS_TONE: Record<string, string> = {
  completed: 'text-circuit-sage-dark border-circuit-sage/30 bg-circuit-sage/10',
  pending: 'text-circuit-dusty-blue-dark border-circuit-dusty-blue/30 bg-circuit-dusty-blue/10',
  review: 'text-circuit-amber-dark border-circuit-amber/30 bg-circuit-amber/10',
  error: 'text-circuit-error border-circuit-error/30 bg-circuit-error/10',
};

export function ActivityTimeline({
  events,
  compact = false,
  className,
}: ActivityTimelineProps) {
  if (events.length === 0) return null;

  return (
    <ul
      className={cn('relative divide-y divide-circuit-border/70', className)}
      role="list"
      aria-label="Activity timeline"
    >
      {events.map((event, index) => {
        const isLast = index === events.length - 1;
        const Icon = event.icon;
        return (
          <li key={event.id} className="relative pl-10 pr-4 py-4">
            <span
              className={cn(
                'absolute left-0 top-3.5 z-10 flex h-7 w-7 items-center justify-center rounded-full border',
                compact ? 'h-5 w-5 top-3' : '',
                STATUS_TONE[event.status ?? 'pending'],
              )}
              aria-hidden="true"
            >
              {Icon ? <Icon className="h-3 w-3" /> : null}
            </span>
            {!isLast && (
              <span
                className={cn(
                  'absolute left-2.5 top-7 bottom-0 w-[1px] bg-circuit-border/50',
                  compact ? 'top-5' : '',
                )}
                aria-hidden="true"
              />
            )}
            <div className="min-w-0">
              <p className="text-sm font-medium text-circuit-text">{event.label}</p>
              <p className="mt-0.5 text-[10px] text-circuit-secondary">
                {event.actor ? `${event.actor} · ` : ''}{event.time ? event.time : ''}
              </p>
            </div>
          </li>
        );
      })}
    </ul>
  );
}
