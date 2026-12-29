import { Outlet } from 'react-router-dom';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/commercial/quotes/inbox', label: 'Quote Inbox' },
  { to: '/commercial/quotes/sent', label: 'Sent Quotes' },
  { to: '/commercial/quotes/new', label: 'New Request' },
  { to: '/commercial/orders', label: 'Orders' },
  { to: '/commercial/notifications', label: 'Notifications' },
];

export function CommercialWorkspace() {
  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Commercial"
        title="Transactions"
        description="Request quotations, negotiate structured offers with every revision preserved, and track frozen commercial terms through the order lifecycle. No payment gateway is involved."
        actions={<SecondaryTabs tabs={TABS} />}
      />
      <Outlet />
    </PageContainer>
  );
}
