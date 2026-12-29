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
import { useOverviewMetrics } from './useOverviewMetrics';

const METRIC_ICONS = {
  totalResources: Layers,
  registeredFacilities: Factory,
  materialProfiles: Microscope,
  assessments: ClipboardList,
  publishedStandards: FileText,
  reportsGenerated: FileText,
  pendingEvidenceReviews: Shield,
};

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
      status: hasDocs ? 'completed' : 'active',
    },
    {
      label: 'Extract',
      description: 'Parse materials, properties and source citations.',
      status: hasDocs ? (hasProfiles ? 'completed' : 'active') : 'pending',
    },
    {
      label: 'Characterise',
      description: 'Resolve material identities and normalise units.',
      status: hasProfiles ? (hasAssessments ? 'completed' : 'active') : 'pending',
    },
    {
      label: 'Assess',
      description: 'Evaluate suitability against application limits.',
      status: hasAssessments ? 'completed' : hasProfiles ? 'active' : 'pending',
    },
    {
      label: 'Check Standards',
      description: 'Verify governing editions and clause requirements.',
      status: hasStandards ? 'completed' : 'pending',
    },
    {
      label: 'Report',
      description: 'Export reproducible evidence-backed PDFs.',
      status: hasReports ? 'completed' : hasAssessments ? 'active' : 'pending',
    },
  ];

  const activityEvents: Array<{
    id: string;
    label: string;
    actor: string;
    time: string;
    status: 'completed' | 'pending' | 'error';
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
          : event.action.includes('created') || event.action.includes('login')
            ? 'completed'
            : 'pending',
    })) ?? [];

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

      {/* Key Metrics Section */}
      <section aria-label="Key operational metrics">
        <div className="flex items-center justify-between gap-4 mb-6">
          <div className="space-y-1">
            <p className="eyebrow">Organisation Overview</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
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
          {Object.entries(metrics).map(([key, metric]) => (
            <MetricCard
              key={key}
              label={metric.label}
              value={metric.value}
              to={metric.to}
              icon={METRIC_ICONS[key as keyof typeof METRIC_ICONS]}
              emptyMessage="No records yet"
            />
          ))}
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Editorial Feature Cards */}
        <section aria-label="Key capabilities">
          <div className="space-y-1">
            <p className="eyebrow">Explore Capabilities</p>
            <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
          </div>

          <div className="grid gap-4 lg:grid-cols-1">
            <Card className="feature-card-sage p-6">
              <div className="flex items-start gap-3">
                <Layers className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
                <div>
                  <h3 className="font-display text-lg font-medium text-circuit-text mb-1">
                    Material Explorer
                  </h3>
                  <p className="text-sm text-circuit-secondary">
                    Browse canonical material identities, view profiles and
                    metadata.
                  </p>
                </div>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => navigate('/materials/explorer')}
              >
                Explore materials
                <ArrowRight className="h-3.5 w-3.5 ml-1" aria-hidden="true" />
              </Button>
            </Card>

            <Card className="feature-card-pink p-6">
              <div className="flex items-start gap-3">
                <ClipboardList className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
                <div>
                  <h3 className="font-display text-lg font-medium text-circuit-text mb-1">
                    Suitability Assessment
                  </h3>
                  <p className="text-sm text-circuit-secondary">
                    Evaluate materials against application requirements and
                    governing standards.
                  </p>
                </div>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => navigate('/materials/assessments/new')}
              >
                Start assessment
                <ArrowRight className="h-3.5 w-3.5 ml-1" aria-hidden="true" />
              </Button>
            </Card>

            <Card className="feature-card-cyan p-6">
              <div className="flex items-start gap-3">
                <Network className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
                <div>
                  <h3 className="font-display text-lg font-medium text-circuit-text mb-1">
                    Industrial Exchange
                  </h3>
                  <p className="text-sm text-circuit-secondary">
                    Discover supply and demand opportunities, predictive
                    matching and recovery pathways.
                  </p>
                </div>
              </div>
              <Button
                size="sm"
                variant="outline"
                onClick={() => navigate('/exchange/opportunities')}
              >
                Browse opportunities
                <ArrowRight className="h-3.5 w-3.5 ml-1" aria-hidden="true" />
              </Button>
            </Card>
          </div>
        </section>

        {/* Editorial Split Section - Workflow */}
        <section aria-label="Core workflow">
          <div className="space-y-1">
            <p className="eyebrow">Engineering Journey</p>
            <span className="section-rule-cyan bg-circuit-info" aria-hidden="true" />
          </div>

          <Card className="p-8">
            <h2 className="font-display text-3xl font-medium text-circuit-text mb-3">
              From Document to Decision
            </h2>
            <p className="text-base text-circuit-secondary mb-8 max-w-2xl">
              Track your material through every stage. Each step creates auditable evidence you can rely on.
            </p>

            {/* Horizontal workflow on desktop, vertical on mobile */}
            <div className="hidden md:flex items-center justify-between gap-4 mb-6">
              {workflowSteps.map((step, idx) => (
                <div key={step.label} className="flex-1 relative">
                  <div className="flex flex-col items-center text-center">
                    <div className={`flex h-10 w-10 items-center justify-center rounded-full border-2 mb-3 ${
                      step.status === 'completed' 
                        ? 'bg-circuit-accent border-circuit-accent text-circuit-surface' 
                        : step.status === 'active'
                        ? 'bg-circuit-surface border-circuit-accent text-circuit-accent'
                        : 'bg-circuit-surface border-circuit-border text-circuit-secondary'
                    }`}>
                      <span className="font-mono text-sm font-semibold">{idx + 1}</span>
                    </div>
                    <h3 className="font-sans text-sm font-semibold text-circuit-text mb-1">
                      {step.label}
                    </h3>
                    <p className="text-xs text-circuit-secondary leading-relaxed">
                      {step.description}
                    </p>
                  </div>
                  {idx < workflowSteps.length - 1 && (
                    <div className={`absolute top-5 left-[calc(50%+20px)] right-[calc(-50%+20px)] h-0.5 ${
                      step.status === 'completed' ? 'bg-circuit-accent' : 'bg-circuit-border'
                    }`} />
                  )}
                </div>
              ))}
            </div>

            {/* Mobile vertical stepper */}
            <div className="md:hidden">
              <Stepper steps={workflowSteps} />
            </div>
          </Card>
        </section>
      </div>

      {/* Action Queue & Recent Activity */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card className="p-6 flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="space-y-1">
              <p className="eyebrow">Action Queue</p>
              <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
            </div>
            <AlertCircle className="h-4 w-4 text-circuit-accent" aria-hidden="true" />
          </div>

          {isLoading ? (
            <LoadingState label="Checking action items…" className="py-6" />
          ) : actionItems.length === 0 ? (
            <EmptyState
              compact
              icon={ClipboardList}
              title="No pending action items"
              description="Failed ingestion jobs, assessments requiring technical review, and unverified standards will appear here."
            />
          ) : (
            <ul className="divide-y divide-circuit-border/60">
              {actionItems.map((item) => (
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
                      <StatusBadge status={item.status} />
                      <ArrowRight
                        className="h-3.5 w-3.5 text-circuit-secondary group-hover:text-circuit-primary"
                        aria-hidden="true"
                      />
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card className="p-6 flex flex-col">
          <div className="flex items-center justify-between gap-2 mb-4">
            <div className="space-y-1">
              <p className="eyebrow">Recent Activity</p>
              <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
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
