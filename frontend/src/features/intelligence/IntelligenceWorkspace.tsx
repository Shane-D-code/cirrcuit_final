import { Outlet } from 'react-router-dom';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { PageHeader } from '@/components/layout/PageHeader';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/intelligence', label: 'Overview' },
  { to: '/intelligence/quality', label: 'Material Quality' },
  { to: '/intelligence/forecasting', label: 'Supply & Demand' },
  { to: '/intelligence/recovery', label: 'Resource Recovery' },
  { to: '/intelligence/predictive', label: 'Predictive Exchange' },
  { to: '/intelligence/governance', label: 'Model Governance' },
];

export function IntelligenceWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Phase 9 Intelligence"
        accent="cyan"
        title="Intelligence"
        description={
          "Unified ML intelligence workspace. Material quality, supply-demand forecasting, resource recovery, predictive exchange, and model governance. Intelligence is integrated contextually into material, exchange, and transaction workflows — not isolated in a separate dashboard."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />
      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
