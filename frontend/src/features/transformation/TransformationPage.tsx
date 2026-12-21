import { RefreshCw } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function TransformationPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Transformation (PATHFINDER)"
        icon={RefreshCw}
        description="PATHFINDER will identify and sequence treatment pathways that convert a by-product into a specification-ready industrial input."
        plannedCapabilities={[
          'Candidate treatment and processing pathways for each resource.',
          'Quality and specification constraints for receiving processes.',
          'Evidence links for each proposed transformation step.',
          'Traceable pathway versions suitable for audit and comparison.',
        ]}
        boundaryNote="No transformation pathways or treatment recommendations are being produced in this build."
      />
    </PageContainer>
  );
}
