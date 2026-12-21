import { Layers } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function ResourcesPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Resource Discovery"
        icon={Layers}
        description="Resource Discovery will become CIRCUIT's registry for industrial waste streams, by-products and excess capacity, including the material and facility context required by downstream analysis."
        plannedCapabilities={[
          'Structured industrial resource records with ownership, quantity and availability.',
          'Chemical and physical material characterisation linked to source documents.',
          'Facility profiles with PostGIS-backed location metadata for logistics analysis.',
          'Evidence references, confidence scores, model versions and algorithm versions.',
        ]}
        boundaryNote="No resources have been registered and no material properties are being extracted. The resource metrics on Overview intentionally show an empty state."
      />
    </PageContainer>
  );
}
