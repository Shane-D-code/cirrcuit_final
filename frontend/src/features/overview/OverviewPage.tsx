import { Factory, FileCheck2, Layers, Recycle, Sparkles } from 'lucide-react';
import { PageContainer } from '@/components/layout/PageContainer';
import { Badge } from '@/components/ui/Badge';
import { MetricCard } from '@/features/overview/components/MetricCard';
import { PlatformStatusCard } from '@/features/overview/components/PlatformStatusCard';
import { QuickActions } from '@/features/overview/components/QuickActions';
import { RecentActivity } from '@/features/overview/components/RecentActivity';
import { WorkflowSection } from '@/features/overview/components/WorkflowSection';
import { useMyOrganisation } from '@/hooks/useOrganisation';
import { useAuthStore } from '@/stores/authStore';
import { formatRole, getFirstName } from '@/utils/format';

const METRICS = [
  {
    label: 'Total resources',
    icon: Layers,
    emptyMessage: 'No industrial resources are registered yet.',
  },
  {
    label: 'Registered facilities',
    icon: Factory,
    emptyMessage: 'No facilities have been added to your network.',
  },
  {
    label: 'Potential matches',
    icon: Sparkles,
    emptyMessage: 'No compatibility analysis has been run.',
  },
  {
    label: 'Resource recovery',
    icon: Recycle,
    emptyMessage: 'No recovery outcomes or volumes recorded.',
  },
];

export function OverviewPage() {
  const user = useAuthStore((state) => state.user);
  const organisationQuery = useMyOrganisation();

  if (!user) {
    return null;
  }

  const firstName = getFirstName(user.full_name);
  const organisationName = organisationQuery.data?.name;

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-6 shadow-panel sm:p-8">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30 [background-size:40px_40px]" />
        <div className="pointer-events-none absolute -right-24 -top-28 h-72 w-72 rounded-full bg-circuit-emerald/[0.12] blur-3xl" />
        <div className="relative flex flex-col gap-6 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span className="h-1.5 w-1.5 rounded-full bg-circuit-lime shadow-[0_0_10px_rgba(163,230,53,0.7)]" aria-hidden="true" />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-emerald">
                Industrial symbiosis command centre
              </p>
            </div>
            <h2 className="mt-4 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              Welcome back, {firstName}
            </h2>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-circuit-muted sm:text-[15px]">
              {organisationName
                ? `You are working in ${organisationName} as ${formatRole(user.role).toLowerCase()}.`
                : `You are working as ${formatRole(user.role).toLowerCase()}.`}{' '}
              CIRCUIT will help your organisation turn underutilised industrial resources into
              economically and environmentally valuable inputs.
            </p>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-faint">
              This workspace is a verified foundation build: identity, organisation isolation and
              audit trails are live. Scientific material intelligence and matching modules are not
              active yet.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="lime">Foundation · Batch 01</Badge>
            <Badge variant="neutral">Organisation isolated</Badge>
            <Badge variant="cyan">
              <FileCheck2 className="h-3 w-3" aria-hidden="true" />
              Audit ready
            </Badge>
          </div>
        </div>
      </section>

      <section aria-label="Industrial metrics" className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        {METRICS.map((metric) => (
          <MetricCard key={metric.label} {...metric} />
        ))}
      </section>

      <div className="grid gap-6 xl:grid-cols-[minmax(0,1.65fr)_minmax(310px,0.85fr)]">
        <div className="space-y-6">
          <WorkflowSection />
          <RecentActivity />
        </div>
        <div className="space-y-6">
          <PlatformStatusCard />
          <QuickActions />
        </div>
      </div>
    </PageContainer>
  );
}
