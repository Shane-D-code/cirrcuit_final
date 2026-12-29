import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/policy/sources', label: 'Sources' },
  { to: '/policy/documents', label: 'Documents' },
  { to: '/policy/clauses', label: 'Clauses' },
  { to: '/policy/extractions', label: 'Review queue' },
  { to: '/policy/obligations', label: 'Obligations' },
  { to: '/policy/applicability-rules', label: 'Applicability Rules' },
  { to: '/policy/compliance-profiles', label: 'Compliance Profiles' },
  { to: '/policy/compliance-assessments', label: 'Compliance Assessments' },
];

export function PolicyWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Regulatory source registry"
        description={
          "Registered regulatory authorities, source repositories and policy documents. " +
          "AI-extracted clause candidates are never authoritative until a reviewer approves them."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
