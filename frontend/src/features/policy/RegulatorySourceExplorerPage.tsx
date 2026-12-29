import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import { Shield, Link } from 'lucide-react';
import { policyService } from './api.service';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { SearchBar } from '@/components/workspace/SearchBar';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';

const AUTHORITY_TYPES = ['central', 'state', 'board', 'department', 'other'];
const SOURCE_TIERS = ['statutory', 'regulatory', 'administrative', 'technical', 'other'];

function VerificationBadge({ status }: { status: string }) {
  const verified = status === 'verified';
  return <Badge variant={verified ? 'success' : 'neutral'}>{verified ? 'Verified' : 'Unverified'}</Badge>;
}

export function RegulatorySourceExplorerPage() {
  const navigate = useNavigate();
  const [search, setSearch] = useState('');

  const { data: authorities = [], isPending: authoritiesPending } = useQuery({
    queryKey: ['policy', 'authorities', search],
    queryFn: async () =>
      policyService.listAuthorities({ search: search || undefined }),
    staleTime: 15_000,
  });

  const { data: sources = [], isPending: sourcesPending } = useQuery({
    queryKey: ['policy', 'sources'],
    queryFn: async () => policyService.listSources(),
    staleTime: 15_000,
  });

  if (authoritiesPending || sourcesPending) {
    return <LoadingState label="Loading policy registry…" className="py-8" />;
  }

  const filteredAuthorities = authorities.filter((a) =>
    a.name.toLowerCase().includes(search.toLowerCase()),
  );

  return (
    <div className="space-y-6">
      <section>
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary">
              Regulatory authorities
            </h2>
            <p className="text-circuit-text-sm">
              Issuing authorities (MoEFCC, CPCB, SPCB, e-Gazette, BIS, …). Global
              reference authorities are visible to every organisation.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/policy/sources/new')}
          >
            Register authority
          </Button>
        </div>
        <SearchBar
          placeholder="Search authorities…"
          value={search}
          onChange={setSearch}
          className="mt-4"
        />
        <DataTable
          columns={[
            { key: 'name', label: 'Name' },
            { key: 'jurisdiction', label: 'Jurisdiction' },
            { key: 'authority_type', label: 'Type' },
            {
              key: 'verification_status',
              label: 'Verification',
              render: (_v, row) => <VerificationBadge status={row.verification_status} />,
            },
          ]}
          data={filteredAuthorities}
          getRowKey={(row) => row.id}
          emptyIcon={Shield}
          emptyTitle="No authorities registered"
          emptyDescription={
            "Register the regulatory authorities relevant to your organisation. " +
            "This does not assert legal applicability."
          }
        />
      </section>

      <section className="pt-8 border-t border-circuit-border/50">
        <div className="flex flex-col sm:flex-row sm:items-end sm:justify-between gap-4">
          <div>
            <h2 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary">
              Official source repositories
            </h2>
            <p className="text-circuit-text-sm">
              Official websites and document repositories per authority. Retrieval
              respects source terms and rate limits.
            </p>
          </div>
          <Button
            variant="outline"
            size="sm"
            onClick={() => navigate('/policy/sources/new')}
          >
            Register source
          </Button>
        </div>
        <DataTable
          columns={[
            { key: 'name', label: 'Name' },
            {
              key: 'url',
              label: 'URL',
              render: (_v, row) => (
                <a
                  href={row.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-circuit-primary underline underline-offset-4 text-sm"
                >
                  {row.url}
                </a>
              ),
            },
            {
              key: 'reliability_score',
              label: 'Reliability',
              render: (_v, row) => (
                <span className="text-circuit-text-sm">
                  {row.reliability_score ?? '-'}
                </span>
              ),
            },
          ]}
          data={sources}
          getRowKey={(row) => row.id}
          emptyIcon={Link}
          emptyTitle="No sources registered"
          emptyDescription="Add official source repositories for the authorities above."
        />
      </section>

      <RegisterAuthorityForm />
    </div>
  );
}

function RegisterAuthorityForm() {
  const [name, setName] = useState('');
  const [jurisdiction, setJurisdiction] = useState('');
  const [authorityType, setAuthorityType] = useState(AUTHORITY_TYPES[0]);
  const [sourceTier, setSourceTier] = useState(SOURCE_TIERS[0]);
  const [submitting, setSubmitting] = useState(false);

  async function handleSubmit(event: React.FormEvent) {
    event.preventDefault();
    setSubmitting(true);
    try {
      await policyService.createAuthority({
        name,
        jurisdiction: jurisdiction || undefined,
        authority_type: authorityType,
        source_tier: sourceTier,
      });
      setName('');
      setJurisdiction('');
      window.dispatchEvent(new Event('policy:authority-created'));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Card className="border-t border-circuit-border/50 pt-8">
      <h2 className="text-sm font-semibold uppercase tracking-wider text-circuit-secondary mb-4">
        Register a new authority
      </h2>
      <form onSubmit={handleSubmit} className="space-y-4 p-4">
        <div className="space-y-2">
          <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary block mb-1">
            Authority name
          </label>
          <Input
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="e.g. Central Pollution Control Board"
          />
        </div>
        <div className="space-y-2">
          <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary block mb-1">
            Jurisdiction
          </label>
          <Input
            value={jurisdiction}
            onChange={(e) => setJurisdiction(e.target.value)}
            placeholder="e.g. IN"
          />
        </div>
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="space-y-2">
            <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary block mb-1">
              Authority type
            </label>
            <Select
              value={authorityType}
              onValueChange={(value) => setAuthorityType(value)}
            >
              {AUTHORITY_TYPES.map((t) => (
                <Select.Option key={t} value={t}>
                  {t}
                </Select.Option>
              ))}
            </Select>
          </div>
          <div className="space-y-2">
            <label className="text-[10px] font-mono uppercase tracking-[0.14em] text-circuit-secondary block mb-1">
              Source tier
            </label>
            <Select
              value={sourceTier}
              onValueChange={(value) => setSourceTier(value)}
            >
              {SOURCE_TIERS.map((t) => (
                <Select.Option key={t} value={t}>
                  {t}
                </Select.Option>
              ))}
            </Select>
          </div>
        </div>
        <Button type="submit" disabled={submitting}>
          {submitting ? 'Registering…' : 'Register authority'}
        </Button>
      </form>
    </Card>
  );
}
