import { Network } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function OptimisationPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Network Optimisation (SYNERGY-OPT)"
        icon={Network}
        description="SYNERGY-OPT will optimise transport, facility allocation and exchange networks across economic and environmental objectives."
        plannedCapabilities={[
          'Transport and logistics modelling between facilities.',
          'Resource allocation across multiple consumers and suppliers.',
          'Multi-objective optimisation covering cost, emissions and recovery.',
          'Explainable allocation results linked to their input assumptions.',
        ]}
        boundaryNote="No transport routes, allocations, costs or recovery volumes are being calculated."
      />
    </PageContainer>
  );
}
