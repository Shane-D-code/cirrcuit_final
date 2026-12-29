import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/standards/library', label: 'Library' },
  { to: '/standards/review-queue', label: 'Review Queue' },
];

export function StandardsWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Standards intelligence"
        accent="amber"
        title="Standards library"
        description={
          "Browse governing standards, their editions and clauses. Unverified clauses are never presented as authoritative published requirements."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
