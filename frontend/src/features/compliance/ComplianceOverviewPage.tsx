import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  FileText,
  CheckSquare,
  AlertTriangle,
  Upload,
  TrendingUp,
  Shield,
} from 'lucide-react';
import { EditorialHero } from '@/components/workspace/EditorialHero';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

/**
 * Compliance workspace overview — editorial landing page.
 * Explains what Compliance does and provides clear navigation.
 */
export function ComplianceOverviewPage() {
  const navigate = useNavigate();

  return (
    <div className="space-y-10">
      {/* Editorial Hero */}
      <EditorialHero
        eyebrow="COMPLIANCE"
        headline="Understand your obligations."
        description="CIRCUIT helps industrial organisations navigate the complex regulatory landscape. Extract obligations from regulatory documents, map applicability rules, assess compliance profiles, and monitor regulatory changes that affect your operations."
        actions={[
          {
            label: 'View Standards',
            href: '/compliance/standards',
            icon: BookOpen,
            variant: 'primary',
          },
          {
            label: 'Browse Obligations',
            href: '/compliance/obligations',
            icon: CheckSquare,
            variant: 'secondary',
          },
          {
            label: 'Add Source',
            href: '/compliance/sources',
            icon: Upload,
            variant: 'ghost',
          },
        ]}
        accent="pink"
      />

      {/* How Compliance Works */}
      <section aria-label="How compliance works">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Understanding the Process</p>
          <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
        </div>

        <div className="graph-paper rounded-lg border border-circuit-border p-8">
          <h2 className="font-display text-3xl font-medium text-circuit-text mb-6">
            From Regulation to Compliance Profile
          </h2>
          
          <div className="grid gap-6 md:grid-cols-4">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-light mb-2">
                <FileText className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 1</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Add Sources
              </h3>
              <p className="text-sm text-circuit-secondary">
                Register regulatory sources and upload authoritative policy documents.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-light mb-2">
                <CheckSquare className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 2</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Extract Obligations
              </h3>
              <p className="text-sm text-circuit-secondary">
                CIRCUIT extracts obligations, requirements, and prohibitions from policy documents.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-light mb-2">
                <Shield className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 3</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Define Rules
              </h3>
              <p className="text-sm text-circuit-secondary">
                Map applicability rules to materials, processes, and jurisdictions.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-light mb-2">
                <AlertTriangle className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 4</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Assess Compliance
              </h3>
              <p className="text-sm text-circuit-secondary">
                Evaluate materials and operations against applicable obligations.
              </p>
            </div>
          </div>

          <div className="mt-8 flex gap-3">
            <Button
              variant="primary"
              onClick={() => navigate('/compliance/sources')}
            >
              <Upload className="h-4 w-4 mr-2" aria-hidden="true" />
              Add Regulatory Source
            </Button>
            <Button
              variant="secondary"
              onClick={() => navigate('/compliance/standards')}
            >
              <BookOpen className="h-4 w-4 mr-2" aria-hidden="true" />
              Browse Standards
            </Button>
          </div>
        </div>
      </section>

      {/* Key Capabilities */}
      <section aria-label="Compliance capabilities">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">What You Can Do</p>
          <span className="section-rule-cyan" aria-hidden="true" style={{ backgroundColor: '#A9DDE0' }} />
        </div>

        <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-3">
          <Card className="feature-card-sage p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
                <BookOpen className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Standards Library
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Browse governing standards, editions, and clause requirements across industries.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/standards')}
            >
              View Standards
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-pink p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-light/20">
                <FileText className="h-6 w-6 text-circuit-light" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Regulatory Sources
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Manage regulatory authorities, policy documents, and source citations.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/sources')}
            >
              View Sources
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-cyan p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-info/20">
                <CheckSquare className="h-6 w-6 text-circuit-info" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Obligations
                </h3>
                <p className="text-sm text-circuit-secondary">
                  View extracted obligations, requirements, and prohibitions with source traceability.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/obligations')}
            >
              Browse Obligations
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-ivory p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-border/40">
                <Shield className="h-6 w-6 text-circuit-text" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Applicability Rules
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Define which obligations apply to specific materials, processes, or jurisdictions.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/obligations')}
            >
              Manage Rules
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-sage p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-accent/20">
                <AlertTriangle className="h-6 w-6 text-circuit-accent" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                  Compliance Assessments
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Assess materials and operations against applicable regulatory obligations.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/assessments')}
            >
              View Assessments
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
                  Change Intelligence
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Monitor regulatory changes, amendments, and new obligations affecting your operations.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/compliance/intelligence')}
            >
              View Changes
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>
        </div>
      </section>

      {/* Important Notice */}
      <section aria-label="Compliance notice">
        <Card className="border-circuit-light bg-circuit-light/5 p-6">
          <div className="flex gap-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-lg bg-circuit-light/20 shrink-0">
              <AlertTriangle className="h-6 w-6 text-circuit-light" aria-hidden="true" />
            </div>
            <div>
              <h3 className="font-display text-lg font-medium text-circuit-text mb-2">
                Important: Compliance is not certification
              </h3>
              <p className="text-sm text-circuit-secondary mb-4">
                CIRCUIT helps you understand regulatory obligations and assess compliance status. 
                It does not provide legal advice or regulatory certification. Always consult qualified 
                regulatory experts and obtain appropriate third-party certifications where required.
              </p>
              <p className="text-xs text-circuit-secondary italic">
                CIRCUIT provides decision support tools for compliance management. Final compliance 
                determinations remain the responsibility of authorised regulatory personnel within 
                your organisation.
              </p>
            </div>
          </div>
        </Card>
      </section>

      {/* Quick Actions */}
      <section aria-label="Quick actions">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Get Started</p>
          <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
        </div>

        <Card className="p-6">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div>
              <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                Ready to map your compliance landscape?
              </h3>
              <p className="text-sm text-circuit-secondary max-w-2xl">
                Start by browsing industry standards or adding regulatory sources relevant to your operations.
              </p>
            </div>
            <div className="flex gap-3 shrink-0">
              <Button
                variant="primary"
                onClick={() => navigate('/compliance/standards')}
              >
                <BookOpen className="h-4 w-4 mr-2" aria-hidden="true" />
                Browse Standards
              </Button>
              <Button
                variant="secondary"
                onClick={() => navigate('/compliance/sources')}
              >
                <Upload className="h-4 w-4 mr-2" aria-hidden="true" />
                Add Source
              </Button>
            </div>
          </div>
        </Card>
      </section>
    </div>
  );
}
