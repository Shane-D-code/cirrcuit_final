import { BarChart3 } from 'lucide-react';
import { ModulePlaceholder } from '@/components/common/ModulePlaceholder';
import { PageContainer } from '@/components/layout/PageContainer';

export function ReportsPage() {
  return (
    <PageContainer>
      <ModulePlaceholder
        moduleName="Reports"
        icon={BarChart3}
        description="Reports will turn verified platform activity and analysis into decision-ready exports for operators, auditors and partners."
        plannedCapabilities={[
          'Organisation-scoped operational and sustainability summaries.',
          'Material passport and exchange reporting.',
          'Evidence indexes for audit and compliance review.',
          'Export formats for internal and external stakeholders.',
        ]}
        boundaryNote="No reports are available because the underlying resource, matching and exchange data does not exist yet."
      />
    </PageContainer>
  );
}
