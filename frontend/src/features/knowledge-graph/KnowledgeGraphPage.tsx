import { Network, Shield, Microscope } from 'lucide-react';
import { PageContainer } from '@/components/layout/PageContainer';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { CytoscapeGraphExplorer } from './components/CytoscapeGraphExplorer';

export function KnowledgeGraphPage() {
  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30" />
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div>
            <h2 className="text-sm font-semibold text-circuit-text tracking-tight">Industrial Knowledge Graph</h2>
            <p className="text-xs text-circuit-muted">
              Explore organisations, facilities, processes, materials, and resource flows
              through a connected, evidence-backed industrial intelligence network.
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="emerald">Evidence-backed</Badge>
            <Badge variant="cyan">Organisation-scoped</Badge>
            <Badge variant="neutral">Verified vs proposed</Badge>
          </div>
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <Card className="col-span-1 lg:col-span-2">
          <div className="p-4">
            <h3 className="text-xs font-mono font-medium uppercase tracking-tighter text-circuit-muted mb-3">
              Graph Explorer
            </h3>
            <CytoscapeGraphExplorer />
          </div>
        </Card>
        <Card className="col-span-1 lg:col-span-1 p-4">
          <h3 className="text-xs font-mono font-medium uppercase tracking-tighter text-circuit-muted mb-3">
            What the graph shows
          </h3>
          <ul className="space-y-3 text-sm text-circuit-text/90">
            <li className="flex items-start gap-2">
              <Network className="h-4 w-4 shrink-0 text-circuit-sage-dark mt-0.5" />
              <span className="leading-relaxed">Organisations, facilities, sectors, and processes.</span>
            </li>
            <li className="flex items-start gap-2">
              <Microscope className="h-4 w-4 shrink-0 text-circuit-cyan mt-0.5" />
              <span className="leading-relaxed">Material concepts, waste streams, by-products, and recovered resources.</span>
            </li>
            <li className="flex items-start gap-2">
              <Shield className="h-4 w-4 shrink-0 text-circuit-sage-dark mt-0.5" />
              <span className="leading-relaxed">Verified vs proposed relationships with full evidence traceability.</span>
            </li>
          </ul>
        </Card>
      </div>
    </PageContainer>
  );
}
