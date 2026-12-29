import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/assessments/new', label: 'New' },
  { to: '/assessments/history', label: 'History' },
  { to: '/assessments/reports', label: 'Reports' },
  { to: '/assessments/applications', label: 'Applications' },
];

export function AssessmentsWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Assessments workspace"
        accent="pink"
        title="Application suitability"
        description={
          "Select a characterised material and an industrial application, evaluate each requirement against the evidence, and generate a decision-ready report. No scores are invented and no certification is issued."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
