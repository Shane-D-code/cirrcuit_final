import { FileCheck2 } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function PassportsPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Material Passports"
        icon={FileCheck2}
        description="Material Passports will provide traceable, evidence-backed records of a material's origin, treatment, quality and chain of custody."
        plannedCapabilities={[
          'Versioned material passports for completed exchanges.',
          'Origin, custody, treatment and quality evidence in one record.',
          'Links to source documents, audit events and confidence scores.',
          'Exportable records suitable for auditors and receiving facilities.',
        ]}
        boundaryNote="No material passports exist yet because no resources, exchanges or scientific analyses have been recorded."
      />
    </PageContainer>
  );
}
