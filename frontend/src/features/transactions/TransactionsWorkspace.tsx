import { Outlet } from 'react-router-dom';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { PageHeader } from '@/components/layout/PageHeader';
import { SecondaryTabs } from '@/components/workspace/SecondaryTabs';

const TABS = [
  { to: '/transactions/quotes/inbox', label: 'Quote Inbox' },
  { to: '/transactions/quotes/sent', label: 'Sent Quotes' },
  { to: '/transactions/quotes/new', label: 'New Request' },
  { to: '/transactions/orders', label: 'Orders' },
  { to: '/transactions/shipments', label: 'Shipments' },
  { to: '/transactions/custody-timeline', label: 'Custody Timeline' },
  { to: '/transactions/delivery-confirmation', label: 'Delivery Confirmation' },
  { to: '/transactions/disputes', label: 'Disputes' },
  { to: '/transactions/notifications', label: 'Notifications' },
];

export function TransactionsWorkspace() {
  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Transactions & Logistics"
        accent="amber"
        title="Transactions"
        description={
          "Request quotations, negotiate structured offers, track orders and shipments, manage chain of custody, confirm delivery, and resolve disputes. Order, quote and shipment information is available contextually from detail pages."
        }
        actions={<SecondaryTabs tabs={TABS} />}
      />
      <div className="min-h-[400px]">
        <Outlet />
      </div>
    </div>
  );
}
