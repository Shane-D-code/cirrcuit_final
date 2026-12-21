import { FlaskConical } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function CompatibilityPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Compatibility (ECHO-Match)"
        icon={FlaskConical}
        description="ECHO-Match will evaluate scientific compatibility between an industrial resource and a potential application, including required treatment and quality constraints."
        plannedCapabilities={[
          'Evidence-backed compatibility assessments between resources and applications.',
          'Treatment requirements and constraints for each candidate match.',
          'Confidence scores with traceable model and algorithm versions.',
          'Comparison of candidate consumers for a given material stream.',
        ]}
        boundaryNote="No compatibility scores, candidate matches or material claims are being generated. The potential matches metric remains an honest empty state."
      />
    </PageContainer>
  );
}
