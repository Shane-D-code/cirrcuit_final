import { useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  FileText,
  Layers,
  ListTree,
  Microscope,
  Shield,
  Upload,
  Search,
} from 'lucide-react';
import { EditorialHero } from '@/components/workspace/EditorialHero';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';

/**
 * Materials workspace overview — editorial landing page.
 * Explains what Materials does and provides clear navigation.
 */
export function MaterialsOverviewPage() {
  const navigate = useNavigate();

  return (
    <div className="space-y-10">
      {/* Editorial Hero */}
      <EditorialHero
        eyebrow="MATERIALS"
        headline="Know your materials."
        description="CIRCUIT helps you characterise, understand, and assess industrial materials. Upload technical documents, extract properties, build canonical material profiles, and evaluate suitability against application requirements."
        actions={[
          {
            label: 'Upload Document',
            href: '/materials/documents',
            icon: Upload,
            variant: 'primary',
          },
          {
            label: 'Explore Materials',
            href: '/materials/explorer',
            icon: Search,
            variant: 'secondary',
          },
          {
            label: 'Start Assessment',
            href: '/materials/assessments/new',
            icon: Microscope,
            variant: 'ghost',
          },
        ]}
        accent="sage"
      />

      {/* How Materials Works */}
      <section aria-label="How materials works">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Understanding the Process</p>
          <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
        </div>

        <div className="graph-paper rounded-lg border border-circuit-border p-8">
          <h2 className="font-display text-3xl font-medium text-circuit-text mb-6">
            From Document to Material Profile
          </h2>
          
          <div className="grid gap-6 md:grid-cols-3">
            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-sage-dark mb-2">
                <FileText className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 1</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Upload Evidence
              </h3>
              <p className="text-sm text-circuit-secondary">
                Submit technical documents, test reports, certificates, or material sheets in PDF or CSV format.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-cyan-dark mb-2">
                <ListTree className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 2</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Extract Properties
              </h3>
              <p className="text-sm text-circuit-secondary">
                CIRCUIT extracts material identities, properties, test methods, and source citations from your documents.
              </p>
            </div>

            <div className="space-y-2">
              <div className="flex items-center gap-2 text-circuit-terracotta-dark mb-2">
                <Layers className="h-5 w-5" aria-hidden="true" />
                <span className="font-mono text-xs uppercase tracking-wider">Step 3</span>
              </div>
              <h3 className="font-display text-lg font-medium text-circuit-text">
                Build Profiles
              </h3>
              <p className="text-sm text-circuit-secondary">
                Material identities are resolved to canonical profiles with normalised properties and provenance.
              </p>
            </div>
          </div>

          <div className="mt-8 flex gap-3">
            <Button
              variant="primary"
              onClick={() => navigate('/materials/documents')}
            >
              <Upload className="h-4 w-4 mr-2" aria-hidden="true" />
              Upload Your First Document
            </Button>
            <Button
              variant="secondary"
              onClick={() => navigate('/materials/explorer')}
            >
              <Search className="h-4 w-4 mr-2" aria-hidden="true" />
              Explore Existing Materials
            </Button>
          </div>
        </div>
      </section>

      {/* Key Capabilities */}
      <section aria-label="Materials capabilities">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">What You Can Do</p>
          <span className="section-rule-pink bg-circuit-light" aria-hidden="true" />
        </div>

        <div className="grid gap-4 md:grid-cols-2">
          <Card className="feature-card-sage p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-circuit-sage/30 bg-circuit-sage-light">
                <Layers className="h-6 w-6 text-circuit-sage-dark" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                  Material Explorer
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Search and browse canonical material identities. View properties, evidence sources, and quality profiles.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/materials/explorer')}
            >
              Explore Materials
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-pink p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-circuit-pink/30 bg-circuit-pink-light">
                <FileText className="h-6 w-6 text-circuit-pink-dark" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                  Document Library
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Upload technical PDFs, certificates, test reports, and material data sheets. Track extraction status.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/materials/documents')}
            >
              View Documents
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-cyan p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-circuit-cyan/30 bg-circuit-cyan-light">
                <Microscope className="h-6 w-6 text-circuit-cyan-dark" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                  Suitability Assessment
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Evaluate materials against application requirements. Generate evidence-backed assessment reports.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/materials/assessments/new')}
            >
              Start Assessment
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>

          <Card className="feature-card-amber p-6">
            <div className="flex items-start gap-4 mb-4">
              <div className="flex h-12 w-12 items-center justify-center rounded-lg border border-circuit-amber/30 bg-circuit-amber-light">
                <Shield className="h-6 w-6 text-circuit-amber-dark" aria-hidden="true" />
              </div>
              <div className="flex-1">
                <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                  Evidence Review
                </h3>
                <p className="text-sm text-circuit-secondary">
                  Review extracted evidence, verify property values, and approve material profiles.
                </p>
              </div>
            </div>
            <Button
              variant="secondary"
              size="sm"
              onClick={() => navigate('/materials/evidence')}
            >
              Review Evidence
              <ArrowRight className="h-3.5 w-3.5 ml-2" aria-hidden="true" />
            </Button>
          </Card>
        </div>
      </section>

      {/* Quick Actions */}
      <section aria-label="Quick actions">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Get Started</p>
          <span className="section-rule-cyan" aria-hidden="true" style={{ backgroundColor: '#A9DDE0' }} />
        </div>

        <Card className="p-6">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between gap-4">
            <div>
              <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                Ready to characterise your materials?
              </h3>
              <p className="text-sm text-circuit-secondary max-w-2xl">
                Upload a technical document or start exploring existing material profiles. CIRCUIT will help you understand what you have and what it can do.
              </p>
            </div>
            <div className="flex gap-3 shrink-0">
              <Button
                variant="primary"
                onClick={() => navigate('/materials/documents')}
              >
                <Upload className="h-4 w-4 mr-2" aria-hidden="true" />
                Upload Document
              </Button>
              <Button
                variant="secondary"
                onClick={() => navigate('/materials/explorer')}
              >
                <Search className="h-4 w-4 mr-2" aria-hidden="true" />
                Explore Materials
              </Button>
            </div>
          </div>
        </Card>
      </section>
    </div>
  );
}
