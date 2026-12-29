import { Outlet } from 'react-router-dom';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';

export function ExchangeWorkspace() {
  return (
    <PageContainer className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        accent="pink"
        title="Listings"
        description={
          "Publish and browse industrial material supply and demand listings. Verified organisations can list fly ash and other materials for exchange."
        }
      />
      <Outlet />
    </PageContainer>
  );
}
