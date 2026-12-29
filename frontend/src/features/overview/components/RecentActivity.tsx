import {
  Activity,
  Building2,
  LogIn,
  LogOut,
  ShieldAlert,
  UserPlus,
  UserRound,
  type LucideIcon,
} from 'lucide-react';
import { EmptyState } from '@/components/common/EmptyState';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { Card } from '@/components/ui/Card';
import { useAuditEvents } from '@/hooks/useAuditEvents';
import { useAuthStore } from '@/stores/authStore';
import type { AuditEvent } from '@/types';
import { getApiError } from '@/utils/apiError';
import { formatDateTime, formatTimeAgo } from '@/utils/format';

const ACTION_LABELS: Record<string, string> = {
  'auth.registered': 'Account registered',
  'auth.login': 'Signed in',
  'auth.logout': 'Signed out',
  'auth.refresh_token_reuse_detected': 'Revoked session reuse blocked',
  'user.profile_updated': 'Profile updated',
  'organisation.updated': 'Organisation profile updated',
  'organisation.created': 'Organisation record created',
};

const ACTION_ICONS: Record<string, LucideIcon> = {
  'auth.registered': UserPlus,
  'auth.login': LogIn,
  'auth.logout': LogOut,
  'auth.refresh_token_reuse_detected': ShieldAlert,
  'user.profile_updated': UserRound,
  'organisation.updated': Building2,
  'organisation.created': Building2,
};

export function RecentActivity() {
  const user = useAuthStore((state) => state.user);
  const activityQuery = useAuditEvents(8);

  const renderContent = () => {
    if (activityQuery.isPending) {
      return <LoadingState label="Loading recent activity…" className="py-8" />;
    }
    if (activityQuery.isError) {
      return (
        <ErrorState
          compact
          title="Activity unavailable"
          message={getApiError(activityQuery.error).message}
          onRetry={() => void activityQuery.refetch()}
        />
      );
    }
    if (activityQuery.data.length === 0) {
      return (
        <EmptyState
          compact
          icon={Activity}
          title="No activity recorded yet"
          description="Sign-ins and profile changes will appear here as your organisation uses CIRCUIT."
        />
      );
    }

    return (
      <ul className="divide-y divide-circuit-border/70">
        {activityQuery.data.map((event: AuditEvent) => {
          const Icon = ACTION_ICONS[event.action] ?? Activity;
          const label = ACTION_LABELS[event.action] ?? event.action.replace(/[._]/g, ' ');
          const actor =
            event.actor_user_id === null
              ? 'System'
              : event.actor_user_id === user?.id
                ? 'You'
                : 'Organisation member';
          return (
            <li key={event.id} className="flex items-start gap-3 py-3.5 first:pt-0 last:pb-0">
              <span className="mt-0.5 flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-circuit-border bg-circuit-surface/60 text-circuit-muted">
                <Icon className="h-3.5 w-3.5" aria-hidden="true" />
              </span>
              <div className="min-w-0 flex-1">
                <p className="text-sm font-medium text-circuit-text">{label}</p>
                <p className="mt-0.5 text-xs text-circuit-faint">
                  {actor} ·{' '}
                  <time dateTime={event.created_at} title={formatDateTime(event.created_at)}>
                    {formatTimeAgo(event.created_at)}
                  </time>
                </p>
              </div>
            </li>
          );
        })}
      </ul>
    );
  };

  return (
    <Card className="p-5 sm:p-6">
      <div className="mb-4">
        <p className="eyebrow">Audit trail</p>
        <h2 className="mt-2 text-lg font-semibold tracking-tight text-circuit-text">Recent activity</h2>
        <p className="mt-1 text-xs leading-relaxed text-circuit-muted">
          Real events recorded for your organisation only. Audit records are append-only.
        </p>
      </div>
      {renderContent()}
    </Card>
  );
}
