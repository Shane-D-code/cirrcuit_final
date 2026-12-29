import { Outlet } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/administration', label: 'Organisation', end: true },
  { to: '/administration/users', label: 'Users and Roles' },
  { to: '/administration/memberships', label: 'Memberships' },
  { to: '/administration/invitations', label: 'Invitations' },
  { to: '/administration/verification', label: 'Verification' },
  { to: '/administration/permits', label: 'Permits' },
  { to: '/administration/evidence-access', label: 'Evidence Access' },
  { to: '/administration/audit', label: 'Audit' },
  { to: '/administration/health', label: 'Health' },
];

export function AdministrationWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Administration"
        title="Organisation settings"
        description={
          "Manage your organisation, users and roles, and review the audit trail and system health. Actions are gated by your role."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />

      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
