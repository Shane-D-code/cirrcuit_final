import { useQuery } from '@tanstack/react-query';
import { Activity } from 'lucide-react';
import { healthService } from '@/services/health.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { LoadingState } from '@/components/common/LoadingState';

export function SystemHealthPage() {
  const healthQuery = useQuery({
    queryKey: ['administration', 'health'],
    queryFn: async () => healthService.getHealth(),
    staleTime: 30_000,
  });

  const readyQuery = useQuery({
    queryKey: ['administration', 'ready'],
    queryFn: async () => healthService.getReadiness(),
    staleTime: 30_000,
  });

  if (healthQuery.isPending || readyQuery.isPending) {
    return <LoadingState label="Checking system health…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Activity className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          System health
        </h2>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Platform liveness and readiness. Readiness verifies the database and
        PostGIS extension are available.
      </p>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <HealthMetricCard label="Service" value={healthQuery.data?.service ?? '—'} />
        <HealthMetricCard label="Version" value={healthQuery.data?.version ?? '—'} />
        <HealthMetricCard label="Environment" value={healthQuery.data?.environment ?? '—'} />
        <HealthMetricCard
          label="Database"
          value={readyQuery.data?.checks.database === 'ok' ? 'OK' : 'Unavailable'}
        />
      </div>

      <Card className="p-5">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-3">
          Readiness checks
        </h3>
        <div className="space-y-3">
          <CheckRow
            label="Database"
            ok={readyQuery.data?.checks.database === 'ok'}
            value={readyQuery.data?.checks.database ?? 'unknown'}
          />
          <CheckRow
            label="PostGIS"
            ok={readyQuery.data?.checks.postgis === 'enabled'}
            value={`${readyQuery.data?.checks.postgis ?? 'unknown'}${
              readyQuery.data?.checks.postgis_version ? ` (${readyQuery.data.checks.postgis_version})` : ''
            }`}
          />
        </div>
        <p className="mt-3 text-[10px] text-circuit-faint">
          Checked at {readyQuery.data?.timestamp ?? '—'}
        </p>
      </Card>

      {readyQuery.data?.status === 'not_ready' && (
        <Card className="p-5 border-[#C95454]/30 bg-[#C95454]/10">
          <p className="text-sm text-[#6a2323]">
            The platform is not ready. The database or PostGIS extension is unavailable.
          </p>
        </Card>
      )}
    </div>
  );
}

function HealthMetricCard({ label, value }: { label: string; value: string }) {
  return (
    <Card className="p-4">
      <p className="font-mono text-[10px] font-medium uppercase tracking-[0.16em] text-circuit-secondary">
        {label}
      </p>
      <p className="mt-1 text-sm font-mono text-circuit-text">{value}</p>
    </Card>
  );
}

function CheckRow({ label, ok, value }: { label: string; ok: boolean; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 p-3 rounded-lg border border-circuit-border bg-circuit-surface">
      <span className="text-sm text-circuit-text">{label}</span>
      <Badge
        variant={ok ? 'green' : 'error'}
        className="text-[10px]"
      >
        {ok ? 'OK' : 'Not OK'}
      </Badge>
      <span className="text-sm font-mono text-circuit-secondary">{value}</span>
    </div>
  );
}
