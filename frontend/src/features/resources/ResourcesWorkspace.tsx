import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/resources/documents', label: 'Documents' },
  { to: '/resources/materials', label: 'Materials' },
  { to: '/resources/properties', label: 'Properties' },
  { to: '/resources/evidence', label: 'Evidence' },
];

export function ResourcesWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Resources workspace"
        title="Resource intelligence"
        description={
          "Ingest industrial documents, resolve materials to canonical identities, inspect measured properties and trace every value back to its source evidence."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
