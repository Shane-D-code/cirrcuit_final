import { Card } from '@/components/ui/Card';
import { PageContainer } from '@/components/layout/PageContainer';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { useAuthStore } from '@/stores/authStore';

export function ListingReviewQueuePage() {
  const user = useAuthStore((state) => state.user);

  return (
    <PageContainer className="max-w-4xl space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Exchange"
        title="Listing Review Queue"
        description={
          'Review pending listing submissions. Only platform reviewers can approve or reject listings.'
        }
      />

      <Card className="p-5 sm:p-6">
        <div className="flex items-start justify-between mb-6">
          <div>
            <h3 className="text-base font-semibold text-circuit-text">
              Pending Reviews
            </h3>
            <p className="mt-1 text-xs text-circuit-muted">
              No listings pending review.
            </p>
          </div>
        </div>

        <div className="py-8 text-center text-circuit-secondary">
          No listings awaiting review at this time.
        </div>

        <div className="mt-6 p-4 bg-circuit-surface rounded-lg border border-circuit-border/50">
          <h4 className="text-xs font-semibold text-circuit-muted uppercase tracking-wider mb-3">
            Reviewer Guidelines
          </h4>
          <ul className="text-sm text-circuit-text space-y-2 list-disc list-inside">
            <li>
              Verify the organisation and facility verification status before
              approving.
            </li>
            <li>
              Confirm material profile exists and matches the material concept.
            </li>
            <li>
              Ensure a suitability assessment is linked where applicable.
            </li>
            <li>
              Do not claim CIRCUIT certification of any material.
            </li>
            <li>
              Legal review is required before enabling real-world trading
              workflows.
            </li>
          </ul>
        </div>

        <div className="mt-6 text-xs text-circuit-muted">
          <p>
            Current user role: {user?.role ?? 'unknown'} • Organisation:{' '}
            {user?.organisation_id ?? 'none'}
          </p>
        </div>
      </Card>
    </PageContainer>
  );
}
