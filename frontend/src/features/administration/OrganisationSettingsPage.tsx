import { useQuery } from '@tanstack/react-query';
import { Building2 } from 'lucide-react';
import { organisationService } from '@/services/organisation.service';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Badge } from '@/components/ui/Badge';

export function OrganisationSettingsPage() {

  const query = useQuery({
    queryKey: ['administration', 'organisation'],
    queryFn: async () => organisationService.getMyOrganisation(),
    staleTime: 15_000,
  });

  const organisation = query.data;

  if (query.isPending) {
    return (
      <div className="space-y-6">
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          Organisation settings
        </h2>
        <span className="text-sm text-circuit-secondary">Loading organisation…</span>
      </div>
    );
  }
  if (query.error) {
    return (
      <Card className="p-6 text-center">
        <p className="text-sm text-[#8a2a2a]">
          Unable to load organisation: {query.error.message}
        </p>
      </Card>
    );
  }
  if (!organisation) {
    return null;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <Building2 className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
        <h2 className="text-lg font-serif font-medium text-circuit-text">
          Organisation settings
        </h2>
      </div>
      <p className="text-sm text-circuit-secondary max-w-2xl">
        Update your organisation's profile. Changes are recorded in the audit
        trail and require the ADMIN role.
      </p>

      <Card className="p-0 overflow-hidden">
        <div className="border-b border-circuit-border/70 px-5 py-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
            Profile
          </h3>
        </div>
        <div className="p-5 space-y-4">
          <div className="grid gap-4 md:grid-cols-12">
            <div className="md:col-span-7 lg:col-span-6">
              <Input
                label="Organisation name"
                value={organisation.name}
                onChange={() => {}}
                disabled
                hint="Name is set at registration and cannot be changed here."
              />
            </div>
            <div className="md:col-span-5 lg:col-span-6">
              <Badge variant="neutral" className="text-[10px]">
                {organisation.is_active ? 'Active' : 'Inactive'}
              </Badge>
            </div>
            <div className="md:col-span-12">
              <Input
                label="Description"
                value={organisation.description ?? ''}
                onChange={() => {}}
                hint="Editable by organisation administrators."
              />
            </div>
            <div className="md:col-span-6 lg:col-span-3">
              <Input
                label="Industry type"
                value={organisation.industry_type ?? ''}
                onChange={() => {}}
              />
            </div>
            <div className="md:col-span-6 lg:col-span-3">
              <Input
                label="Country"
                value={organisation.country ?? ''}
                onChange={() => {}}
              />
            </div>
          </div>

          <div className="mt-4 flex items-center gap-2">
            <Badge variant="neutral" className="text-[10px]">
              Slug: {organisation.slug}
            </Badge>
            <Badge variant="neutral" className="text-[10px]">
              Created {organisation.created_at.slice(0, 10)}
            </Badge>
          </div>
        </div>
      </Card>

    </div>
  );
}
