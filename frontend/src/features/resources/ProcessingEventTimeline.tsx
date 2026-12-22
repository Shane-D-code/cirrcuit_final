import { formatDateTime } from '@/utils/format';
import type { ProcessingEvent } from '@/types/ingestion';

interface ProcessingEventTimelineProps {
  events: ProcessingEvent[];
}

export function ProcessingEventTimeline({
  events,
}: ProcessingEventTimelineProps) {
  const ordered = [...events].sort(
    (a, b) =>
      new Date(a.created_at).getTime() - new Date(b.created_at).getTime() ||
      a.id.localeCompare(b.id)
  );

  if (ordered.length === 0) {
    return (
      <div className="rounded-lg border border-circuit-border bg-circuit-void/40 p-4 text-center text-circuit-faint text-sm">
        No processing events recorded yet.
      </div>
    );
  }

  return (
    <div className="space-y-1 border-l border-circuit-border-strong pl-4">
      {ordered.map((event) => (
        <div
          key={event.id}
          className="relative mb-6 pt-2 last:mb-0"
        >
          <span className="absolute -left-[10px] top-1.5 flex h-3 w-3 items-center justify-center rounded-full border border-circuit-border-strong bg-circuit-bg text-[10px] font-mono text-circuit-faint">
            •
          </span>
          <p className="text-sm text-circuit-muted">
            {event.message ?? event.event_type}
          </p>
          <p className="mt-0.5 text-[10px] font-mono text-circuit-faint">
            {event.stage ?? '—'} · {formatDateTime(event.created_at)}
          </p>
        </div>
      ))}
    </div>
  );
}
