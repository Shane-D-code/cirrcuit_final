import { Activity, RefreshCw } from 'lucide-react';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { usePlatformHealth } from '@/hooks/usePlatformHealth';
import { cn } from '@/utils/cn';

type CheckTone = 'ok' | 'error' | 'pending' | 'warning';

interface StatusRowProps {
  label: string;
  detail: string;
  tone: CheckTone;
  statusLabel: string;
}

const TONE_DOT: Record<CheckTone, string> = {
  ok: 'bg-circuit-emerald shadow-[0_0_10px_rgba(16,185,129,0.6)]',
  error: 'bg-circuit-danger',
  pending: 'bg-circuit-amber animate-pulse-soft',
  warning: 'bg-circuit-amber',
};

const TONE_TEXT: Record<CheckTone, string> = {
  ok: 'text-emerald-300',
  error: 'text-red-300',
  pending: 'text-amber-200',
  warning: 'text-amber-200',
};

function StatusRow({ label, detail, tone, statusLabel }: StatusRowProps) {
  return (
    <li className="flex items-center justify-between gap-4 py-3">
      <div className="min-w-0">
        <p className="text-sm font-medium text-circuit-text">{label}</p>
        <p className="mt-0.5 truncate text-xs text-circuit-faint">{detail}</p>
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <span className={cn('h-1.5 w-1.5 rounded-full', TONE_DOT[tone])} aria-hidden="true" />
        <span className={cn('font-mono text-[10px] uppercase tracking-[0.12em]', TONE_TEXT[tone])}>
          {statusLabel}
        </span>
      </div>
    </li>
  );
}

export function PlatformStatusCard() {
  const { healthQuery, readinessQuery } = usePlatformHealth();
  const readiness = readinessQuery.data;
  const isRefreshing = healthQuery.isFetching || readinessQuery.isFetching;

  const apiTone: CheckTone = healthQuery.isPending
    ? 'pending'
    : healthQuery.isError
      ? 'error'
      : 'ok';
  const apiLabel = apiTone === 'pending' ? 'Checking' : apiTone === 'error' ? 'Unreachable' : 'Operational';
  const apiDetail = healthQuery.data
    ? `${healthQuery.data.service} API v${healthQuery.data.version} · ${healthQuery.data.environment}`
    : apiTone === 'error'
      ? 'No response from the API service'
      : 'Contacting the API service';

  const databaseTone: CheckTone = readinessQuery.isPending
    ? 'pending'
    : readinessQuery.isError
      ? 'error'
      : readiness?.checks.database === 'ok'
        ? 'ok'
        : 'error';
  const databaseLabel =
    databaseTone === 'pending'
      ? 'Checking'
      : databaseTone === 'error'
        ? 'Unavailable'
        : 'Connected';
  const databaseDetail =
    databaseTone === 'ok'
      ? 'PostgreSQL connection verified'
      : databaseTone === 'error'
        ? 'Readiness check could not reach PostgreSQL'
        : 'Running database readiness check';

  const postgisCheck = readiness?.checks.postgis;
  const postgisTone: CheckTone = readinessQuery.isPending
    ? 'pending'
    : postgisCheck === 'enabled'
      ? 'ok'
      : 'warning';
  const postgisLabel =
    postgisTone === 'pending'
      ? 'Checking'
      : postgisCheck === 'enabled'
        ? 'Enabled'
        : postgisCheck === 'missing'
          ? 'Missing'
          : 'Unknown';
  const postgisDetail =
    postgisCheck === 'enabled' && readiness?.checks.postgis_version
      ? `PostGIS ${readiness.checks.postgis_version}`
      : postgisTone === 'pending'
        ? 'Checking spatial extension'
        : 'Spatial extension not confirmed';

  const overallTone: CheckTone =
    apiTone === 'pending' || databaseTone === 'pending'
      ? 'pending'
      : apiTone === 'ok' && databaseTone === 'ok' && postgisTone === 'ok'
        ? 'ok'
        : apiTone === 'error' || databaseTone === 'error'
          ? 'error'
          : 'warning';

  const overallBadge =
    overallTone === 'ok'
      ? { variant: 'emerald' as const, label: 'All checks passing' }
      : overallTone === 'pending'
        ? { variant: 'amber' as const, label: 'Checking services' }
        : overallTone === 'error'
          ? { variant: 'danger' as const, label: 'Service unavailable' }
          : { variant: 'amber' as const, label: 'Attention required' };

  const recheck = () => {
    void healthQuery.refetch();
    void readinessQuery.refetch();
  };

  return (
    <Card className="p-5 sm:p-6">
      <div className="flex items-start justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <Activity className="h-4 w-4 text-circuit-emerald" aria-hidden="true" />
            <h2 className="text-sm font-semibold text-circuit-text">Platform status</h2>
          </div>
          <p className="mt-1 text-xs text-circuit-faint">Live checks against this local environment.</p>
        </div>
        <Button
          variant="ghost"
          size="sm"
          onClick={recheck}
          disabled={isRefreshing}
          aria-label="Recheck platform status"
          className="h-8 px-2"
        >
          <RefreshCw className={cn('h-3.5 w-3.5', isRefreshing && 'animate-spin')} aria-hidden="true" />
        </Button>
      </div>

      <div className="mt-4">
        <Badge variant={overallBadge.variant}>{overallBadge.label}</Badge>
      </div>

      <ul className="mt-3 divide-y divide-circuit-border/70 border-y border-circuit-border/70">
        <StatusRow label="API service" detail={apiDetail} tone={apiTone} statusLabel={apiLabel} />
        <StatusRow
          label="PostgreSQL"
          detail={databaseDetail}
          tone={databaseTone}
          statusLabel={databaseLabel}
        />
        <StatusRow label="PostGIS" detail={postgisDetail} tone={postgisTone} statusLabel={postgisLabel} />
      </ul>

      <p className="mt-3 text-[11px] leading-relaxed text-circuit-faint">
        Readiness results refresh automatically every 60 seconds. Database connectivity and the
        PostGIS extension are verified by the backend readiness endpoint.
      </p>
    </Card>
  );
}
