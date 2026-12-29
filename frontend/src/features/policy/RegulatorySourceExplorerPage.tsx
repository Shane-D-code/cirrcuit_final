import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Shield, Plus } from 'lucide-react';
import { policyService } from './api.service';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Alert } from '@/components/ui/Alert';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { SearchBar } from '@/components/workspace/SearchBar';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { getApiError } from '@/utils/apiError';

const AUTHORITY_TYPES = ['central', 'state', 'board', 'department', 'other'];
const SOURCE_TIERS = ['statutory', 'regulatory', 'administrative', 'technical', 'other'];

function VerificationBadge({ status }: { status: string }) {
  const verified = status === 'verified';
  return <Badge variant={verified ? 'success' : 'neutral'}>{verified ? 'Verified' : 'Unverified'}</Badge>;
}

export function RegulatorySourceExplorerPage() {
  const queryClient = useQueryClient();
  const [search, setSearch] = useState('');

  // Authority form state
  const [showAuthorityForm, setShowAuthorityForm] = useState(false);
  const [authName, setAuthName] = useState('');
  const [authJurisdiction, setAuthJurisdiction] = useState('');
  const [authType, setAuthType] = useState('central');
  const [authTier, setAuthTier] = useState('regulatory');
  const [authError, setAuthError] = useState<string | null>(null);

  // Source form state
  const [showSourceForm, setShowSourceForm] = useState(false);
  const [srcAuthorityId, setSrcAuthorityId] = useState('');
  const [srcName, setSrcName] = useState('');
  const [srcUrl, setSrcUrl] = useState('');
  const [srcAccessTerms, setSrcAccessTerms] = useState('');
  const [srcReliability, setSrcReliability] = useState('0.8');
  const [srcError, setSrcError] = useState<string | null>(null);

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

  const createAuthorityMutation = useMutation({
    mutationFn: policyService.createAuthority,
    onSuccess: (created) => {
      setAuthError(null);
      setAuthName('');
      setAuthJurisdiction('');
      setShowAuthorityForm(false);
      setSrcAuthorityId(created.id);
      queryClient.invalidateQueries({ queryKey: ['policy', 'authorities'] });
    },
    onError: (err) => {
      setAuthError(getApiError(err).message);
    },
  });

  const createSourceMutation = useMutation({
    mutationFn: policyService.createSource,
    onSuccess: () => {
      setSrcError(null);
      setSrcName('');
      setSrcUrl('');
      setSrcAccessTerms('');
      setShowSourceForm(false);
      queryClient.invalidateQueries({ queryKey: ['policy', 'sources'] });
    },
    onError: (err) => {
      setSrcError(getApiError(err).message);
    },
  });

  const handleAuthoritySubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    if (!authName.trim()) {
      setAuthError('Authority name is required.');
      return;
    }
    createAuthorityMutation.mutate({
      name: authName.trim(),
      jurisdiction: authJurisdiction.trim() || null,
      authority_type: authType,
      source_tier: authTier,
      verification_status: 'unverified',
    });
  };

  const handleSourceSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setSrcError(null);
    const effectiveAuthorityId = srcAuthorityId || authorities[0]?.id || '';
    if (!effectiveAuthorityId) {
      setSrcError('Please register or select a regulatory authority first.');
      return;
    }
    if (!srcName.trim() || !srcUrl.trim()) {
      setSrcError('Source name and URL are required.');
      return;
    }
    const parsedScore = srcReliability ? Number(srcReliability) : null;
    createSourceMutation.mutate({
      authority_id: effectiveAuthorityId,
      name: srcName.trim(),
      url: srcUrl.trim(),
      access_terms: srcAccessTerms.trim() || null,
      reliability_score: parsedScore != null && !Number.isNaN(parsedScore) ? parsedScore : null,
    });
  };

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
            onClick={() => setShowAuthorityForm((v) => !v)}
          >
            <Plus className="h-3.5 w-3.5 mr-1" />
            Register authority
          </Button>
        </div>

        {showAuthorityForm && (
          <Card className="mt-4 p-4">
            <form onSubmit={handleAuthoritySubmit} className="space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-text">
                New regulatory authority
              </h3>
              {authError && <Alert variant="error" title="Unable to register authority">{authError}</Alert>}
              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  id="authority-name"
                  label="Authority name *"
                  placeholder="e.g. Central Pollution Control Board (CPCB)"
                  value={authName}
                  onChange={(e) => setAuthName(e.target.value)}
                />
                <Input
                  id="authority-jurisdiction"
                  label="Jurisdiction"
                  placeholder="e.g. India"
                  value={authJurisdiction}
                  onChange={(e) => setAuthJurisdiction(e.target.value)}
                />
                <Select
                  id="authority-type"
                  label="Authority type"
                  value={authType}
                  onChange={(e) => setAuthType(e.target.value)}
                >
                  {AUTHORITY_TYPES.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </Select>
                <Select
                  id="authority-tier"
                  label="Source tier"
                  value={authTier}
                  onChange={(e) => setAuthTier(e.target.value)}
                >
                  {SOURCE_TIERS.map((t) => (
                    <option key={t} value={t}>{t}</option>
                  ))}
                </Select>
              </div>
              <div className="flex items-center gap-2 pt-1">
                <Button type="submit" size="sm" isLoading={createAuthorityMutation.isPending}>
                  Save authority
                </Button>
                <Button type="button" size="sm" variant="ghost" onClick={() => setShowAuthorityForm(false)}>
                  Cancel
                </Button>
              </div>
            </form>
          </Card>
        )}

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
            onClick={() => {
              if (!srcAuthorityId && authorities[0]?.id) {
                setSrcAuthorityId(authorities[0].id);
              }
              setShowSourceForm((v) => !v);
            }}
          >
            <Plus className="h-3.5 w-3.5 mr-1" />
            Register source
          </Button>
        </div>

        {showSourceForm && (
          <Card className="mt-4 p-4">
            <form onSubmit={handleSourceSubmit} className="space-y-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-text">
                New regulatory source
              </h3>
              {srcError && <Alert variant="error" title="Unable to register source">{srcError}</Alert>}
              <div className="grid gap-3 sm:grid-cols-2">
                <Select
                  id="source-authority"
                  label="Issuing authority *"
                  value={srcAuthorityId || authorities[0]?.id || ''}
                  onChange={(e) => setSrcAuthorityId(e.target.value)}
                >
                  {authorities.map((a) => (
                    <option key={a.id} value={a.id}>{a.name}</option>
                  ))}
                </Select>
                <Input
                  id="source-name"
                  label="Source name *"
                  placeholder="e.g. CPCB Fly Ash Notification Portal"
                  value={srcName}
                  onChange={(e) => setSrcName(e.target.value)}
                />
                <Input
                  id="source-url"
                  label="Official URL *"
                  placeholder="https://cpcb.nic.in/..."
                  value={srcUrl}
                  onChange={(e) => setSrcUrl(e.target.value)}
                />
                <Input
                  id="source-reliability"
                  label="Reliability score (0–1)"
                  value={srcReliability}
                  onChange={(e) => setSrcReliability(e.target.value)}
                />
              </div>
              <Input
                id="source-access-terms"
                label="Access terms / notes"
                value={srcAccessTerms}
                onChange={(e) => setSrcAccessTerms(e.target.value)}
              />
              <div className="flex items-center gap-2 pt-1">
                <Button type="submit" size="sm" isLoading={createSourceMutation.isPending}>
                  Save source
                </Button>
                <Button type="button" size="sm" variant="ghost" onClick={() => setShowSourceForm(false)}>
                  Cancel
                </Button>
              </div>
            </form>
          </Card>
        )}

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
            {
              key: 'last_monitored_at',
              label: 'Last monitored',
              render: (_v, row) => (
                <span className="text-circuit-text-sm">
                  {row.last_monitored_at
                    ? new Date(row.last_monitored_at).toLocaleDateString()
                    : 'Never'}
                </span>
              ),
            },
          ]}
          data={sources}
          getRowKey={(row) => row.id}
          emptyIcon={Shield}
          emptyTitle="No sources registered"
          emptyDescription="Add an official source URL under a registered authority."
          className="mt-4"
        />
      </section>
    </div>
  );
}
