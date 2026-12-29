import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/network/summary', label: 'Summary' },
  { to: '/network/facilities', label: 'Facilities' },
  { to: '/network/processes', label: 'Processes' },
  { to: '/network/flows', label: 'Flows' },
  { to: '/network/graph', label: 'Graph' },
];

export function NetworkWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Industrial network"
        accent="dusty-blue"
        title="Resource flows & symbiosis"
        description={
          "Explore registered facilities, processes, materials and the potential and actual resource flows between them. Potential flows are never presented as confirmed transfers."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
