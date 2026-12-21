import { Cpu } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function DigitalTwinPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Industrial Digital Twin"
        icon={Cpu}
        description="The digital twin will simulate candidate exchanges and material flows before physical or commercial commitments are made."
        plannedCapabilities={[
          'Scenario simulation for candidate industrial exchanges.',
          'Material flow and facility capacity modelling.',
          'Geospatial network views built on MapLibre GL JS and PostGIS.',
          'Simulation assumptions and results retained for traceability.',
        ]}
        boundaryNote="No simulations are running and no geospatial facility data exists. The MapLibre and PostGIS foundations are installed for a later batch."
      />
    </PageContainer>
  );
}
