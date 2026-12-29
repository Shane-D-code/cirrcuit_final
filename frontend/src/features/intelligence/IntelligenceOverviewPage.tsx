import { useNavigate } from 'react-router-dom';
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  Clock,
  Shield,
  TrendingUp,
  Lightbulb,
  Database,
} from 'lucide-react';
import { EditorialHero } from '@/components/workspace/EditorialHero';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { LoadingState } from '@/components/common/LoadingState';
import { cn } from '@/utils/cn';
import {
  useForecasts,
  useRecoveryOpportunities,
  useAnomalies,
  usePredictiveOpportunities,
} from '@/features/intelligence';

/**
 * Intelligence workspace overview — editorial landing page with Phase 9 predictive capabilities.
 * Provides clear empty states when insufficient data exists.
 */
export function IntelligenceOverviewPage() {
  const navigate = useNavigate();

  const { data: anomalies, isPending: anomaliesPending } = useAnomalies({ page_size: 5 });
  const { data: forecasts, isPending: forecastsPending } = useForecasts({ page_size: 5 });
  const { data: opportunities, isPending: opportunitiesPending } = useRecoveryOpportunities({ page_size: 5 });
  const { data: predictiveOpportunities, isPending: predictivePending } = usePredictiveOpportunities({ page_size: 5 });

  const isLoading = anomaliesPending || forecastsPending || opportunitiesPending || predictivePending;

  const anomalyItems = anomalies?.items ?? [];
  const forecastItems = forecasts?.items ?? [];
  const opportunityItems = opportunities?.items ?? [];
  const predictiveItems = predictiveOpportunities?.items ?? [];

  const hasAnomalies = anomalyItems.length > 0;
  const hasForecasts = forecastItems.length > 0;
  const hasOpportunities = opportunityItems.length > 0;
  const hasPredictive = predictiveItems.length > 0;
  const hasAnyData = hasAnomalies || hasForecasts || hasOpportunities || hasPredictive;

  return (
    <div className="space-y-10">
      {/* Editorial Hero */}
      <EditorialHero
        eyebrow="INTELLIGENCE"
        headline="Predict what matters."
        description="CIRCUIT uses historical observations and verified evidence to generate material quality predictions, supply-demand forecasts, resource recovery recommendations, and predictive exchange opportunities. Intelligence features become available as your dataset grows."
        actions={[
          {
            label: 'Quality Profiles',
            href: '/intelligence/quality',
            icon: Shield,
            variant: 'primary',
          },
          {
            label: 'View Forecasts',
            href: '/intelligence/forecasting',
            icon: TrendingUp,
            variant: 'secondary',
          },
          {
            label: 'Model Governance',
            href: '/intelligence/governance',
            icon: Database,
            variant: 'ghost',
          },
        ]}
        accent="cyan"
      />

      {/* Intelligence Availability Notice */}
      {!hasAnyData && !isLoading && (
        <section aria-label="Intelligence prerequisites">
          <Card className="border-circuit-info bg-circuit-info/5 p-6">
            <div className="flex gap-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-info/20 shrink-0">
                <Lightbulb className="h-6 w-6 text-circuit-info" aria-hidden="true" />
              </div>
              <div>
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Intelligence features need data
                </h3>
                <p className="text-sm text-circuit-secondary mb-4">
                  Predictive intelligence becomes available as you add materials, upload evidence, 
                  and create verified observations. Each intelligence capability has different data 
                  requirements:
                </p>
                <ul className="space-y-2 text-sm text-circuit-secondary">
                  <li className="flex items-start gap-2">
                    <span className="text-circuit-info">•</span>
                    <span><strong>Quality profiles</strong> require at least 3 verified property observations per material</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-circuit-info">•</span>
                    <span><strong>Forecasts</strong> require 12+ months of supply/demand history</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-circuit-info">•</span>
                    <span><strong>Recovery recommendations</strong> require material profiles and application requirements</span>
                  </li>
                  <li className="flex items-start gap-2">
                    <span className="text-circuit-info">•</span>
                    <span><strong>Predictive matching</strong> requires active supply/demand listings and successful transactions</span>
                  </li>
                </ul>
                <div className="mt-4 flex gap-3">
                  <Button
                    variant="primary"
                    size="sm"
                    onClick={() => navigate('/materials/documents')}
                  >
                    Upload Evidence
                  </Button>
                  <Button
                    variant="secondary"
                    size="sm"
                    onClick={() => navigate('/materials/explorer')}
                  >
                    Browse Materials
                  </Button>
                </div>
              </div>
            </div>
          </Card>
        </section>
      )}

      {/* Intelligence Capabilities */}
      <section aria-label="Intelligence capabilities">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">What Intelligence Provides</p>
          <span className="section-rule-cyan" aria-hidden="true" style={{ backgroundColor: '#A9DDE0' }} />
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <Card className="feature-card-sage p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
                <Shield className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Material Quality
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Predict missing properties, detect anomalies, and understand quality consistency across batches.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Status</span>
                <span className={cn(
                  'font-mono uppercase tracking-wider',
                  hasAnomalies ? 'text-circuit-accent' : 'text-circuit-secondary'
                )}>
                  {hasAnomalies ? `${anomalyItems.length} signals` : 'No data yet'}
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/quality')}
            >
              View Quality Profiles
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-pink p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-light/20">
                <TrendingUp className="h-6 w-6 text-circuit-light" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Supply & Demand
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Time-series forecasts for material supply and demand based on historical patterns.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Status</span>
                <span className={cn(
                  'font-mono uppercase tracking-wider',
                  hasForecasts ? 'text-circuit-light' : 'text-circuit-secondary'
                )}>
                  {hasForecasts ? `${forecastItems.length} forecasts` : 'No data yet'}
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/forecasting')}
            >
              View Forecasts
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-cyan p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-info/20">
                <Lightbulb className="h-6 w-6 text-circuit-info" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Resource Recovery
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Discover alternative applications for underutilized materials in your network.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Status</span>
                <span className={cn(
                  'font-mono uppercase tracking-wider',
                  hasOpportunities ? 'text-circuit-info' : 'text-circuit-secondary'
                )}>
                  {hasOpportunities ? `${opportunityItems.length} opportunities` : 'No data yet'}
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/recovery')}
            >
              View Opportunities
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-ivory p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-border/40">
                <BarChart3 className="h-6 w-6 text-circuit-text" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Predictive Exchange
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Ranked exchange opportunities based on conversion likelihood and fulfillment risk.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Status</span>
                <span className={cn(
                  'font-mono uppercase tracking-wider',
                  hasPredictive ? 'text-circuit-text' : 'text-circuit-secondary'
                )}>
                  {hasPredictive ? `${predictiveItems.length} matches` : 'No data yet'}
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/predictive')}
            >
              View Predictions
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-sage p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
                <Database className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Model Governance
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Track model performance, dataset versions, evaluation results, and drift detection.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Registry</span>
                <span className="font-mono text-xs uppercase tracking-wider text-circuit-secondary">
                  5 models
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/governance')}
            >
              View Registry
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-pink p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-light/20">
                <AlertTriangle className="h-6 w-6 text-circuit-light" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Anomaly Detection
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Identify unusual property values, batch inconsistencies, and quality variations.
                </p>
              </div>
            </div>
            <div className="space-y-2 mb-4">
              <div className="flex items-center justify-between text-xs">
                <span className="text-circuit-secondary">Recent</span>
                <span className={cn(
                  'font-mono uppercase tracking-wider',
                  hasAnomalies ? 'text-circuit-light' : 'text-circuit-secondary'
                )}>
                  {hasAnomalies ? `${anomalyItems.length} detected` : 'None detected'}
                </span>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/intelligence/quality')}
            >
              Review Anomalies
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>
        </div>
      </section>

      {/* Recent Intelligence Signals (only show if data exists) */}
      {hasAnyData && (
        <section aria-label="Recent intelligence signals">
          <div className="space-y-1 mb-6">
            <p className="eyebrow">Recent Signals</p>
            <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
          </div>

          {isLoading ? (
            <LoadingState label="Loading intelligence signals…" className="py-8" />
          ) : (
            <div className="grid gap-4 md:grid-cols-2">
              {hasAnomalies && (
                <Card className="p-5">
                  <div className="flex items-center justify-between gap-2 mb-4">
                    <h3 className="font-display text-lg font-medium text-circuit-text">
                      Quality Anomalies
                    </h3>
                    <AlertTriangle className="h-5 w-5 text-circuit-light" aria-hidden="true" />
                  </div>
                  <ul className="divide-y divide-circuit-border/60">
                    {anomalyItems.slice(0, 3).map((a) => (
                      <li key={a.id} className="py-3">
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                              {a.property_name}
                            </p>
                            <p className="text-sm font-medium text-circuit-text truncate">
                              {a.explanation ?? 'Anomaly detected'}
                            </p>
                          </div>
                          <span className={cn(
                            'font-mono text-[9px] uppercase tracking-wider px-2 py-1 rounded-full',
                            a.severity === 'high' || a.severity === 'critical'
                              ? 'bg-circuit-error/10 text-circuit-error'
                              : 'bg-circuit-light/10 text-circuit-light'
                          )}>
                            {a.severity}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate('/intelligence/quality')}
                    className="mt-4 w-full"
                  >
                    View all anomalies
                  </Button>
                </Card>
              )}

              {hasForecasts && (
                <Card className="p-5">
                  <div className="flex items-center justify-between gap-2 mb-4">
                    <h3 className="font-display text-lg font-medium text-circuit-text">
                      Active Forecasts
                    </h3>
                    <Clock className="h-5 w-5 text-circuit-info" aria-hidden="true" />
                  </div>
                  <ul className="divide-y divide-circuit-border/60">
                    {forecastItems.slice(0, 3).map((f) => (
                      <li key={f.id} className="py-3">
                        <div className="flex items-center justify-between gap-2">
                          <div className="min-w-0">
                            <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                              {f.metric_type}
                            </p>
                            <p className="text-sm font-medium text-circuit-text truncate">
                              {f.material_concept_id}
                            </p>
                          </div>
                          <span className={cn(
                            'font-mono text-[9px] uppercase tracking-wider px-2 py-1 rounded-full',
                            f.status === 'CURRENT'
                              ? 'bg-circuit-accent/10 text-circuit-accent'
                              : 'bg-circuit-light/10 text-circuit-light'
                          )}>
                            {f.status}
                          </span>
                        </div>
                      </li>
                    ))}
                  </ul>
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => navigate('/intelligence/forecasting')}
                    className="mt-4 w-full"
                  >
                    View all forecasts
                  </Button>
                </Card>
              )}
            </div>
          )}
        </section>
      )}

      {/* How Intelligence Works */}
      <section aria-label="How intelligence works">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Understanding Predictions</p>
          <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
        </div>

        <div className="graph-paper rounded-lg border border-circuit-border p-8">
          <h2 className="font-display text-3xl font-medium text-circuit-text mb-6">
            Evidence-Backed Predictive Intelligence
          </h2>
          
          <div className="grid gap-6 md:grid-cols-2">
            <div className="space-y-4">
              <p className="text-sm text-circuit-secondary leading-relaxed">
                CIRCUIT's predictive intelligence uses verified material observations, historical 
                transaction data, and assessment outcomes to generate forecasts and recommendations.
              </p>
              <p className="text-sm text-circuit-secondary leading-relaxed">
                Every prediction includes confidence scores, data sufficiency indicators, and 
                provenance information. When insufficient data exists, CIRCUIT provides baseline 
                estimates or explains why a prediction cannot be generated.
              </p>
            </div>
            <div className="space-y-3">
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-circuit-accent/20 shrink-0">
                  <span className="font-mono text-xs font-semibold text-circuit-accent">1</span>
                </div>
                <div>
                  <h4 className="font-display text-sm font-medium text-circuit-text mb-1">
                    Data Collection
                  </h4>
                  <p className="text-xs text-circuit-secondary">
                    Upload evidence, create materials, record observations
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-circuit-accent/20 shrink-0">
                  <span className="font-mono text-xs font-semibold text-circuit-accent">2</span>
                </div>
                <div>
                  <h4 className="font-display text-sm font-medium text-circuit-text mb-1">
                    Model Training
                  </h4>
                  <p className="text-xs text-circuit-secondary">
                    Models train on verified historical data
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-circuit-accent/20 shrink-0">
                  <span className="font-mono text-xs font-semibold text-circuit-accent">3</span>
                </div>
                <div>
                  <h4 className="font-display text-sm font-medium text-circuit-text mb-1">
                    Prediction Generation
                  </h4>
                  <p className="text-xs text-circuit-secondary">
                    Generate forecasts and recommendations with confidence scores
                  </p>
                </div>
              </div>
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-full bg-circuit-accent/20 shrink-0">
                  <span className="font-mono text-xs font-semibold text-circuit-accent">4</span>
                </div>
                <div>
                  <h4 className="font-display text-sm font-medium text-circuit-text mb-1">
                    Continuous Improvement
                  </h4>
                  <p className="text-xs text-circuit-secondary">
                    Models retrain as new data becomes available
                  </p>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
