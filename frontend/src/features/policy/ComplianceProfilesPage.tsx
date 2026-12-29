import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { policyService } from './api.service';
import type {
  OrganisationComplianceProfile,
  FacilityComplianceProfile,
} from '@/types/policy';

export function ComplianceProfilesPage() {
  const [orgProfiles, setOrgProfiles] = useState<OrganisationComplianceProfile[]>([]);
  const [facilityProfiles, setFacilityProfiles] = useState<FacilityComplianceProfile[]>([]);
  const [activeTab, setActiveTab] = useState<'org' | 'facility'>('org');
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([
      policyService.listOrgProfiles({ limit: 100 }),
      policyService.listFacilityProfiles({ limit: 100 }),
    ]).then(
      ([orgs, facs]) => {
        setOrgProfiles(orgs);
        setFacilityProfiles(facs);
      },
      () => setLoading(false),
    ).finally(() => setLoading(false));
  }, []);

  if (loading) {
    return <div className="flex h-full items-center justify-center">Loading profiles…</div>;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        title="Compliance Profile Management"
        description={
          "Organisation-level and facility-level compliance profiles that reference applicable " +
          "obligations, evidence and previous assessments."
        }
        actions={
          <Button onClick={() => navigate('/policy/compliance-profiles/organisation/new')}>
            New Org Profile
          </Button>
        }
      />

      <div className="flex gap-4">
        <button
          onClick={() => setActiveTab('org')}
          className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
            activeTab === 'org'
              ? 'bg-circuit-sage text-circuit-ink'
              : 'bg-circuit-surface text-circuit-muted hover:bg-circuit-surface/60'
          }`}
        >
          Organisation Profiles
        </button>
        <button
          onClick={() => setActiveTab('facility')}
          className={`px-4 py-2 text-sm font-medium rounded-lg transition-colors ${
            activeTab === 'facility'
              ? 'bg-circuit-sage text-circuit-ink'
              : 'bg-circuit-surface text-circuit-muted hover:bg-circuit-surface/60'
          }`}
        >
          Facility Profiles
        </button>
      </div>

      {activeTab === 'org' ? (
        <div className="overflow-x-auto">
          {orgProfiles.length === 0 ? (
            <div className="text-center py-10 text-gray-500">
              No organisation compliance profiles yet.
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="pb-3 font-medium text-gray-500">Profile ID</th>
                  <th className="pb-3 font-medium text-gray-500">Name</th>
                  <th className="pb-3 font-medium text-gray-500">Obligations</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {orgProfiles.map((p) => (
                  <tr key={p.id} className="cursor-pointer hover:bg-gray-50">
                    <td className="py-3 font-mono">{p.profile_id}</td>
                    <td className="py-3">{p.name}</td>
                    <td className="py-3">{p.applicable_obligation_ids.length}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      ) : (
        <div className="overflow-x-auto">
          {facilityProfiles.length === 0 ? (
            <div className="text-center py-10 text-gray-500">
              No facility compliance profiles yet.
            </div>
          ) : (
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="border-b border-gray-200">
                  <th className="pb-3 font-medium text-gray-500">Profile ID</th>
                  <th className="pb-3 font-medium text-gray-500">Name</th>
                  <th className="pb-3 font-medium text-gray-500">Facility</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {facilityProfiles.map((p) => (
                  <tr key={p.id} className="cursor-pointer hover:bg-gray-50">
                    <td className="py-3 font-mono">{p.profile_id}</td>
                    <td className="py-3">{p.name}</td>
                    <td className="py-3">{p.facility_id}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
        </div>
      )}
    </div>
  );
}
