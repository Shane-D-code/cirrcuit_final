import { useQuery } from '@tanstack/react-query';
import { Factory, LayoutDashboard, Leaf, Network, ArrowRight } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { MetricCard } from '@/components/workspace/MetricCard';
import { EmptyState } from '@/components/common/EmptyState';
import { CircularResourceCycle } from '@/assets/illustrations/circular-resource-cycle';

export function NetworkOverviewPage() {
  const nodesQuery = useQuery({
    queryKey: ['network', 'nodes'],
    queryFn: () => knowledgeGraphService.listNodes(),
    staleTime: 15_000,
  });
  const relationshipsQuery = useQuery({
    queryKey: ['network', 'relationships'],
    queryFn: () => knowledgeGraphService.listRelationships(),
    staleTime: 15_000,
  });

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const nodes = (nodesQuery.data ?? []) as any[];
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const relationships = (relationshipsQuery.data ?? []) as any[];

  const facilities = nodes.filter((n) => n.entity_type === 'FACILITY').length;
  const processes = nodes.filter((n) => n.entity_type === 'INDUSTRIAL_PROCESS').length;
  const materials = nodes.filter(
    (n) =>
      n.entity_type === 'RAW_MATERIAL' ||
      n.entity_type === 'INTERMEDIATE_MATERIAL' ||
      n.entity_type === 'FINISHED_PRODUCT' ||
      n.entity_type === 'WASTE_STREAM' ||
      n.entity_type === 'BYPRODUCT' ||
      n.entity_type === 'RECOVERED_RESOURCE',
  ).length;
  const organisations = nodes.filter((n) => n.entity_type === 'ORGANISATION').length;
  const flows = relationships.filter(
    (r) =>
      r.relationship_type === 'POTENTIAL_RESOURCE_SOURCE_FOR' ||
      r.relationship_type === 'POTENTIAL_RESOURCE_RECEIVER_FOR' ||
      r.relationship_type === 'TRANSFERRED_TO',
  ).length;

  const isLoading = nodesQuery.isPending || relationshipsQuery.isPending;

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="flex items-center gap-2">
          <Network className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
          <h2 className="text-lg font-serif font-medium text-circuit-text">
            Network overview
          </h2>
        </div>
        <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-5">
          {[1, 2, 3, 4, 5].map((i) => (
            <Card key={i} className="p-6">
              <div className="h-3 w-3/4 animate-pulse rounded-md bg-circuit-surface" />
              <div className="mt-3 h-2 w-full animate-pulse rounded-md bg-circuit-surface/60" />
            </Card>
          ))}
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Network className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          Network overview
        </h2>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Registered facilities, processes, materials and the resource flows
        connecting them. Potential resource flows are distinguished from actual
        transfers and are never presented as confirmed transactions.
      </p>

      <div className="grid gap-4 sm:grid-cols-3 lg:grid-cols-5">
        <MetricCard
          label="Registered facilities"
          value={facilities}
          icon={Factory}
          emptyMessage="No facilities registered"
        />
        <MetricCard
          label="Industrial processes"
          value={processes}
          icon={LayoutDashboard}
          emptyMessage="No processes registered"
        />
        <MetricCard
          label="Materials tracked"
          value={materials}
          icon={Leaf}
          emptyMessage="No materials tracked"
        />
        <MetricCard
          label="Organisations"
          value={organisations}
          icon={Factory}
          emptyMessage="No organisations"
        />
        <MetricCard
          label="Resource flows"
          value={flows}
          icon={ArrowRight}
          emptyMessage="No flows recorded"
        />
      </div>

      <section aria-label="Circular economy visualization" className="mt-12">
        <div className="space-y-1 mb-6">
          <p className="eyebrow">Resource Circulation</p>
          <span className="section-rule-sage bg-circuit-accent" aria-hidden="true" />
        </div>

        <div className="graph-paper rounded-lg border border-circuit-border p-8 md:p-12">
          <div className="max-w-4xl mx-auto">
            <h2 className="font-display text-3xl md:text-4xl font-medium text-circuit-text mb-4 text-center">
              Materials in Motion
            </h2>
            <p className="text-base text-circuit-secondary mb-10 text-center max-w-2xl mx-auto">
              Resources move through recovery, processing, use and return. 
              CIRCUIT tracks both potential and actual flows across your industrial network.
            </p>

            <div className="flex justify-center mb-8">
              <CircularResourceCycle className="w-full max-w-md h-auto text-circuit-secondary" />
            </div>

            <div className="grid md:grid-cols-4 gap-4 mt-8">
              <div className="text-center">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-circuit-accent/20 mb-3">
                  <Leaf className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                </div>
                <h3 className="font-sans text-sm font-semibold text-circuit-text mb-1">
                  Recover
                </h3>
                <p className="text-xs text-circuit-secondary leading-relaxed">
                  Identify underutilised resources
                </p>
              </div>
              <div className="text-center">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-circuit-accent/20 mb-3">
                  <Factory className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                </div>
                <h3 className="font-sans text-sm font-semibold text-circuit-text mb-1">
                  Process
                </h3>
                <p className="text-xs text-circuit-secondary leading-relaxed">
                  Transform materials for reuse
                </p>
              </div>
              <div className="text-center">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-circuit-accent/20 mb-3">
                  <LayoutDashboard className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                </div>
                <h3 className="font-sans text-sm font-semibold text-circuit-text mb-1">
                  Apply
                </h3>
                <p className="text-xs text-circuit-secondary leading-relaxed">
                  Use in production systems
                </p>
              </div>
              <div className="text-center">
                <div className="inline-flex h-10 w-10 items-center justify-center rounded-full bg-circuit-accent/20 mb-3">
                  <ArrowRight className="h-5 w-5 text-circuit-accent" aria-hidden="true" />
                </div>
                <h3 className="font-sans text-sm font-semibold text-circuit-text mb-1">
                  Return
                </h3>
                <p className="text-xs text-circuit-secondary leading-relaxed">
                  Complete the circular loop
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <div className="grid gap-6 lg:grid-cols-2 mt-8">
      <div className="grid gap-6 lg:grid-cols-2 mt-8">
        <Card className="p-6">
          <div className="mb-4">
            <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
              Resource Opportunities
            </h3>
            <p className="text-sm text-circuit-secondary">
              Potential recovery and exchange pathways identified across the network.
            </p>
          </div>
            {flows === 0 ? (
              <EmptyState
                compact
                icon={ArrowRight}
                title="No resource flows yet"
                description="Register facilities and processes, then define resource flows to see opportunities here."
              />
            ) : (
              <div className="space-y-3">
                <div className="flex items-center justify-between p-3 rounded-lg border border-circuit-border bg-circuit-surface">
                  <div>
                    <p className="text-sm text-circuit-text">Potential resource flows</p>
                    <p className="text-[10px] text-circuit-secondary">
                      Identified, not yet transferred
                    </p>
                  </div>
                  <span className="text-xl font-mono font-semibold text-circuit-text">{flows}</span>
                </div>
                <p className="mt-3 text-xs text-circuit-faint">
                  A potential flow becomes an actual transfer only when it is
                  verified as executed.
                </p>
              </div>
            )}
          </Card>

          <Card className="p-6">
            <div className="mb-4">
              <h3 className="font-display text-xl font-medium text-circuit-text mb-2">
                Network Composition
              </h3>
            </div>
            <div className="space-y-3">
              <div className="flex items-center justify-between p-3 rounded-lg border border-circuit-border bg-circuit-surface">
                <span className="text-sm text-circuit-text">Facilities</span>
                <span className="font-mono text-circuit-text">{facilities}</span>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-circuit-border bg-circuit-surface">
                <span className="text-sm text-circuit-text">Processes</span>
                <span className="font-mono text-circuit-text">{processes}</span>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-circuit-border bg-circuit-surface">
                <span className="text-sm text-circuit-text">Materials</span>
                <span className="font-mono text-circuit-text">{materials}</span>
              </div>
              <div className="flex items-center justify-between p-3 rounded-lg border border-circuit-border bg-circuit-surface">
                <span className="text-sm text-circuit-text">Organisations</span>
                <span className="font-mono text-circuit-text">{organisations}</span>
              </div>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
