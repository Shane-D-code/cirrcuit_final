import { Outlet } from 'react-router-dom';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';

export function FulfilmentWorkspace() {
  return (
    <PageContainer>
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Fulfilment"
        accent="amber"
        title="Shipments & Traceability"
        description="Track industrial material from source facility through dispatch, transport and final buyer receipt."
      />
      <Outlet />
    </PageContainer>
  );
}
