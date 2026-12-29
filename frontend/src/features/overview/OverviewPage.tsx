import { Link, useNavigate } from 'react-router-dom';
import {
  AlertCircle,
  ArrowRight,
  ClipboardList,
  Factory,
  FileText,
  Layers,
  Microscope,
  Network,
  RefreshCw,
  Shield,
  TrendingUp,
  Upload,
} from 'lucide-react';
import { useAuditEvents } from '@/hooks/useAuditEvents';
import { CircuitHero } from '@/assets/illustrations/circuit-hero';
import { EditorialHero } from '@/components/workspace/EditorialHero';
import { MetricCard } from '@/components/workspace/MetricCard';
import { ActivityTimeline } from '@/components/workspace/ActivityTimeline';
import { Stepper, type StepItem } from '@/components/workflow/Stepper';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

import { StatusBadge } from '@/components/common/StatusBadge';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { useAuthStore } from '@/stores/authStore';
import { formatTimeAgo } from '@/utils/format';
import { cn } from '@/utils/cn';
import { useOverviewMetrics } from './useOverviewMetrics';

const METRIC_ICONS = {
  totalResources: Layers,
  registeredFacilities: Factory,
  materialProfiles: Microscope,
  assessments: ClipboardList,
  publishedStandards: FileText,
  reportsGenerated: FileText,
  pendingEvidenceReviews: Shield,
} as const;

/** Organisation overview card accent colours (per visual identity spec). */
const METRIC_COLOURS: Record<string, 'sage' | 'pink' | 'cyan' | 'amber' | 'dusty-blue' | 'terracotta'> = {
  totalResources: 'sage',          // Resources
  registeredFacilities: 'cyan',    // Facilities
  materialProfiles: 'terracotta',  // Material profiles
  assessments: 'pink',             // Assessments
  publishedStandards: 'dusty-blue',
  reportsGenerated: 'amber',
  pendingEvidenceReviews: 'sage',
};

const CAPABILITIES = [
  {
    color: 'sage' as const,
    icon: Layers,
    title: 'Material Explorer',
    description: 'Browse canonical material identities, view profiles and metadata.',
    to: '/materials/explorer',
    label: 'Explore materials',
  },
  {
    color: 'cyan' as const,
    icon: ClipboardList,
    title: 'Suitability Assessment',
    description: 'Evaluate materials against application requirements and governing standards.',
    to: '/materials/assessments/new',
    label: 'Start assessment',
  },
  {
    color: 'pink' as const,
    icon: TrendingUp,
    title: 'Industrial Exchange',
    description: 'Discover supply and demand opportunities, predictive matching and recovery pathways.',
    to: '/exchange/opportunities',
    label: 'Browse opportunities',
  },
  {
    color: 'amber' as const,
    icon: Shield,
    title: 'Compliance Intelligence',
    description: 'Verify governing standards, editions and clause requirements.',
    to: '/compliance/standards/library',
    label: 'Review standards',
  },
  {
    color: 'dusty-blue' as const,
    icon: Network,
    title: 'Network',
    description: 'Map facilities, processes and resource flows across your network.',
    to: '/network/summary',
    label: 'Open network',
  },
] as const;

export function OverviewPage() {
  const user = useAuthStore((state) => state.user);
  const { metrics, actionItems, isLoading, refetch } = useOverviewMetrics();
  const activityQuery = useAuditEvents(10);
  const navigate = useNavigate();

  if (!user) return null;

  const hasDocs = (metrics.totalResources.value ?? 0) > 0;
  const hasProfiles = (metrics.materialProfiles.value ?? 0) > 0;
  const hasAssessments = (metrics.assessments.value ?? 0) > 0;
  const hasStandards = (metrics.publishedStandards.value ?? 0) > 0;
  const hasReports = (metrics.reportsGenerated.value ?? 0) > 0;

  const workflowSteps: StepItem[] = [
    {
      label: 'Upload',
      description: 'Ingest technical PDFs, sheets or lab CSVs.',
      color: 'sage',
      status: hasDocs ? 'completed' : 'active',
    },
    {
      label: 'Extract',
      description: 'Parse materials, properties and source citations.',
      color: 'cyan',
      status: hasDocs ? (hasProfiles ? 'completed' : 'active') : 'pending',
    },
    {
      label: 'Characterise',
      description: 'Resolve material identities and normalise units.',
      color: 'terracotta',
      status: hasProfiles ? (hasAssessments ? 'completed' : 'active') : 'pending',
    },
    {
      label: 'Assess',
      description: 'Evaluate suitability against application limits.',
      color: 'pink',
      status: hasAssessments ? 'completed' : hasProfiles ? 'active' : 'pending',
    },
    {
      label: 'Check Standards',
      description: 'Verify governing editions and clause requirements.',
      color: 'amber',
      status: hasStandards ? 'completed' : 'pending',
    },
    {
      label: 'Report',
      description: 'Export reproducible evidence-backed PDFs.',
      color: 'dusty-blue',
      status: hasReports ? 'completed' : hasAssessments ? 'active' : 'pending',
    },
  ];

  const activityEvents: Array<{
    id: string;
    label: string;
    actor: string;
    time: string;
    status: 'completed' | 'pending' | 'review' | 'error';
  }> =
    activityQuery.data?.map((event) => ({
      id: event.id,
      label:
        {
          'auth.registered': 'Account registered',
          'auth.login': 'Signed in',
          'auth.logout': 'Signed out',
          'user.profile_updated': 'Profile updated',
          'organisation.updated': 'Organisation updated',
          'organisation.created': 'Organisation created',
        }[event.action] ?? event.action.replace(/[._]/g, ' '),
      actor:
        event.actor_user_id === null
          ? 'System'
          : event.actor_user_id === user.id
            ? 'You'
            : 'Organisation member',
      time: formatTimeAgo(event.created_at),
      status:
        event.action.includes('failed') || event.action.includes('rejected')
          ? 'error'
          : event.action.includes('review')
            ? 'review'
            : event.action.includes('created') || event.action.includes('login')
              ? 'completed'
              : 'pending',
    })) ?? [];

  const categoryIconColour: Record<string, 'sage' | 'pink' | 'amber'> = {
    'Document ingestion': 'sage',
    Assessment: 'pink',
    'Standards review': 'amber',
  };

  return (
    <div className="space-y-8">
      {/* Editorial Hero Section */}
      <EditorialHero
        eyebrow="INDUSTRIAL RESOURCE INTELLIGENCE"
        headline="Make industrial resources work smarter."
        description={
          "Discover materials, understand suitability, connect industrial demand and turn underutilised resources into opportunities. CIRCUIT turns industrial documents into evidence-backed material assessments, verifies compliance against governing standards, and maps circular reuse across your network."
        }
        actions={[
          {
            label: 'Upload Report',
            href: '/materials/documents',
            icon: Upload,
            variant: 'primary',
          },
          {
            label: 'Start Assessment',
            href: '/materials/assessments/new',
            icon: ClipboardList,
            variant: 'secondary',
          },
          {
            label: 'Explore Network',
            href: '/network/summary',
            icon: Network,
            variant: 'ghost',
          },
        ]}
        illustration={<CircuitHero className="w-full h-auto" />}
        accent="sage"
      />

      {/* Key Metrics Section - Organisation overview cards */}
      <section aria-label="Key operational metrics">
        <div className="flex items-center justify-between gap-4 mb-6">
          <div className="space-y-1">
            <p className="eyebrow">Organisation Overview</p>
            <span className="section-rule-sage bg-circuit-sage" aria-hidden="true" />
          </div>
          <Button
            variant="secondary"
            size="sm"
            onClick={refetch}
            isLoading={isLoading}
          >
            <RefreshCw className="h-3.5 w-3.5 mr-1.5" aria-hidden="true" />
            Refresh
          </Button>
        </div>

        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-4">
          {Object.entries(metrics).map(([key, metric]) => {
            const color = METRIC_COLOURS[key];
            return (
              <MetricCard
                key={key}
                label={metric.label}
                value={metric.value}
                to={metric.to}
                icon={METRIC_ICONS[key as keyof typeof METRIC_ICONS]}
                color={color}
                emptyMessage="No records yet"
                className={cn(
                  'border-t-2',
                  `border-circuit-${color}`,
                  'pt-4',
                )}
              />
            );
          })}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Editorial Feature Cards - Explore capabilities */}
        <section aria-label="Key capabilities">
          <div className="space-y-1">
            <p className="eyebrow">Explore Capabilities</p>
            <span className="section-rule-pink bg-circuit-pink" aria-hidden="true" />
          </div>

          <div className="grid gap-4 lg:grid-cols-1">
            {CAPABILITIES.map((capability) => {
              const Icon = capability.icon;
              return (
                <Card
                  key={capability.title}
                  variant={capability.color}
                  className={cn(
                    'p-6',
                    'border-t-2 border-circuit-border pt-4',
                  )}
                >
                  <div className="flex items-start gap-3">
                    <div className={`flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-circuit-${capability.color} bg-circuit-${capability.color}-light`}>
                      <Icon
                        className={`h-5 w-5 text-circuit-${capability.color}-dark`}
                        aria-hidden="true"
                      />
                    </div>
                    <div>
                      <h3 className="font-display text-lg font-medium text-circuit-text mb-1">
                        {capability.title}
                      </h3>
                      <p className="text-sm text-circuit-secondary">
                        {capability.description}
                      </p>
                    </div>
                  </div>
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => navigate(capability.to)}
                  >
                    {capability.label}
                    <ArrowRight className="h-3.5 w-3.5 ml-1" aria-hidden="true" />
                  </Button>
                </Card>
              );
            })}
          </div>
        </section>

        {/* Editorial Split Section - Engineering journey */}
        <section aria-label="Core workflow">
          <div className="space-y-1">
            <p className="eyebrow">Engineering Journey</p>
            <span className="section-rule-sage bg-circuit-sage" aria-hidden="true" />
          </div>

          <Card className="p-8">
            <h2 className="font-display text-3xl font-medium text-circuit-text mb-3">
              From Document to Decision
            </h2>
            <p className="text-base text-circuit-secondary mb-8 max-w-2xl">
              Track your material through every stage. Each step creates auditable evidence you can rely on.
            </p>

            <Stepper steps={workflowSteps} />
          </Card>
        </section>
      </div>

      {/* Action Queue and Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6 flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="space-y-1">
              <p className="eyebrow">Action Queue</p>
              <span className="section-rule-sage bg-circuit-sage" aria-hidden="true" />
            </div>
            <AlertCircle className="h-4 w-4 text-circuit-sage-dark" aria-hidden="true" />
          </div>

          {isLoading ? (
            <LoadingState label="Checking action items…" className="py-6" />
          ) : actionItems.length === 0 ? (
            <EmptyState
              compact
              icon={ClipboardList}
              color="sage"
              title="No pending action items"
              description="Failed ingestion jobs, assessments requiring technical review, and unverified standards will appear here."
            />
          ) : (
            <ul className="divide-y divide-circuit-border/60">
              {actionItems.map((item) => {
                const catColor = categoryIconColour[item.category] ?? 'sage';
                return (
                  <li key={item.id} className="py-3 first:pt-0 last:pb-0">
                    <Link
                      to={item.to}
                      className="group flex items-center justify-between gap-3 rounded-lg p-1.5 -mx-1.5 transition-colors hover:bg-circuit-surface"
                    >
                      <div className="min-w-0">
                        <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-circuit-secondary">
                          {item.category}
                        </p>
                        <p className="text-sm font-medium text-circuit-text truncate group-hover:text-circuit-primary">
                          {item.title}
                        </p>
                      </div>
                      <div className="flex items-center gap-2 shrink-0">
                        <span
                          className={cn(
                            'flex h-5 w-5 shrink-0 items-center justify-center rounded border',
                            `border-circuit-${catColor} bg-circuit-${catColor}-light`,
                          )}
                          aria-hidden="true"
                        >
                          <DocumentIcon
                            className={`h-2.5 w-2.5 text-circuit-${catColor}-dark`}
                          />
                        </span>
                        <StatusBadge status={item.status} />
                        <ArrowRight
                          className="h-3.5 w-3.5 text-circuit-secondary group-hover:text-circuit-primary"
                          aria-hidden="true"
                        />
                      </div>
                    </Link>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>

        <Card className="p-6 flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="space-y-1">
              <p className="eyebrow">Recent Activity</p>
              <span className="section-rule-pink bg-circuit-pink" aria-hidden="true" />
            </div>
            <Button
              variant="ghost"
              size="sm"
              onClick={() => navigate('/administration/audit')}
            >
              View audit
            </Button>
          </div>

          {activityQuery.isPending ? (
            <LoadingState label="Loading activity…" className="py-6" />
          ) : activityQuery.isError ? (
            <p className="py-4 text-sm text-circuit-error">
              Activity unavailable: {activityQuery.error?.message ?? 'Unknown error'}
            </p>
          ) : activityEvents.length === 0 ? (
            <EmptyState
              compact
              icon={ClipboardList}
              color="pink"
              title="No activity recorded yet"
              description="Sign-ins, document uploads and assessments will appear here as your organisation uses CIRCUIT."
            />
          ) : (
            <ActivityTimeline events={activityEvents} />
          )}
        </Card>
      </div>
    </div>
  );
}

const DocumentIcon = ({ className }: { className?: string }) => (
  <svg
    xmlns="http://www.w3.org/2000/svg"
    viewBox="0 0 24 24"
    fill="none"
    stroke="currentColor"
    strokeWidth="1.8"
    strokeLinecap="round"
    strokeLinejoin="round"
    className={className}
    aria-hidden="true"
  >
    <path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z" />
    <polyline points="14 2 14 8 20 8" />
  </svg>
);
