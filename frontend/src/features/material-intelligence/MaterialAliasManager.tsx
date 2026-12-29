import { useState } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Plus,
  Trash2,
  Shield,
  Check,
  Microscope,
  X,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { useAuthStore } from '@/stores/authStore';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from './api.service';
import { formatDateTime } from './utils';
import type {
  MaterialAlias,
  MaterialAliasCreateInput,
  MaterialAliasUpdateInput,
} from '@/types/material-intelligence';

function AliasStatusBadge({ isVerified }: { isVerified: boolean }) {
  return (
    <Badge variant={isVerified ? 'emerald' : 'neutral'}>
      {isVerified ? 'Verified' : 'Unverified'}
    </Badge>
  );
}

export function MaterialAliasManager({
  conceptId,
}: {
  conceptId?: string;
}) {
  const queryClient = useQueryClient();
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  const [search, setSearch] = useState('');
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [aliasName, setAliasName] = useState('');
  const [aliasType, setAliasType] = useState('SYNONYM');
  const [description, setDescription] = useState('');
  const [createError, setCreateError] = useState<string | null>(null);

  const aliasesQuery = useQuery({
    queryKey: ['material-aliases', conceptId, search],
    queryFn: async () => {
      if (conceptId) {
        return materialIntelligenceService.listAliasesForConcept(conceptId);
      }
      const response = await materialIntelligenceService.listAliases({
        search: search || undefined,
      });
      return response.items;
    },
    enabled: true,
  });

  const aliases = aliasesQuery.data ?? [];

  const createAlias = useMutation({
    mutationFn: (payload: MaterialAliasCreateInput) =>
      materialIntelligenceService.createAlias(payload),
    onSuccess: () => {
      setCreateError(null);
      setAliasName('');
      setAliasType('SYNONYM');
      setDescription('');
      setShowCreateForm(false);
      void queryClient.invalidateQueries({
        queryKey: ['material-aliases'],
      });
    },
    onError: (err) => {
      setCreateError(getApiError(err).message);
    },
  });

  const updateAlias = useMutation({
    mutationFn: ({
      aliasId,
      payload,
    }: {
      aliasId: string;
      payload: MaterialAliasUpdateInput;
    }) => materialIntelligenceService.updateAlias(aliasId, payload),
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ['material-aliases'],
      });
    },
    onError: (err) => {
      alert(getApiError(err).message);
    },
  });

  const deleteAlias = useMutation({
    mutationFn: (aliasId: string) =>
      materialIntelligenceService.deleteAlias(aliasId),
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ['material-aliases'],
      });
    },
    onError: (err) => {
      alert(getApiError(err).message);
    },
  });

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setCreateError(null);
    if (!aliasName.trim()) {
      setCreateError('Alias name is required.');
      return;
    }
    createAlias.mutate({
      material_concept_id: conceptId || '',
      alias_name: aliasName.trim(),
      alias_type: aliasType,
      description: description.trim() || null,
    });
  };

  const handleVerify = (alias: AliasWithConcept) => {
    updateAlias.mutate({
      aliasId: alias.id,
      payload: { is_verified: !alias.is_verified },
    });
  };

  const filteredAliases = aliases.filter((a) =>
    a.alias_name.toLowerCase().includes(search.toLowerCase()),
  );

  if (aliasesQuery.isLoading) {
    return (
      <PageContainer className="space-y-6">
        <div className="flex min-h-[400px] items-center justify-center">
          <div className="h-8 w-32 animate-pulse rounded bg-circuit-raised" />
        </div>
      </PageContainer>
    );
  }

  return (
    <PageContainer className="space-y-6">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="relative flex flex-col gap-4 lg:flex-row lg:items-end lg:justify-between">
          <div className="max-w-3xl">
            <div className="flex items-center gap-2.5">
              <span
                className="h-1.5 w-1.5 rounded-full bg-circuit-sage shadow-[0_0_10px_rgba(106,134,62,0.7)]"
                aria-hidden="true"
              />
              <p className="font-mono text-[10px] font-medium uppercase tracking-[0.2em] text-circuit-sage-dark">
                Material aliases
              </p>
            </div>
            <h2 className="mt-3 flex items-center gap-2.5 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
              <Microscope className="h-6 w-6 text-circuit-sage-dark" aria-hidden="true" />
              Material Alias Manager
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-relaxed text-circuit-muted">
              Manage alternative names and identifiers for material concepts.
              Aliases support search and discovery across different naming
              conventions used by organisations, standards, and data sources.
              Verified aliases are trusted for cross-referencing.
            </p>
          </div>
          <div className="flex shrink-0 flex-wrap items-center gap-2">
            <Badge variant="neutral">{filteredAliases.length} alias{filteredAliases.length !== 1 ? 'es' : ''}</Badge>
            {canWrite && (
              <Button
                                variant={showCreateForm ? 'secondary' : 'outline'}
                onClick={() => setShowCreateForm((prev) => !prev)}
              >
                {showCreateForm ? (
                  <X className="h-3.5 w-3.5" aria-hidden="true" />
                ) : (
                  <Plus className="h-3.5 w-3.5" aria-hidden="true" />
                )}
                {showCreateForm ? 'Close' : 'Add alias'}
              </Button>
            )}
          </div>
        </div>
      </section>

      <div className="grid min-w-0 gap-4 xl:grid-cols-[minmax(0,420px)_minmax(0,1fr)]">
        <aside className="min-w-0">
          <Card className="overflow-hidden">
            <div className="border-b border-circuit-border px-4 py-3">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-faint">
                Browse aliases
              </h3>
            </div>
            <div className="px-4 py-4 space-y-4">
              <div className="space-y-2">
                <Input
                  label="Search aliases"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Search alias names…"
                  className="text-sm"
                />
              </div>

              <div className="space-y-2 pt-2 border-t border-circuit-border/60">
                <span className="text-[10px] text-circuit-faint">
                  {filteredAliases.length} alias{filteredAliases.length !== 1 ? 'es' : ''}
                </span>
              </div>
            </div>
          </Card>
        </aside>

        <main className="min-w-0 flex flex-col">
          {aliasesQuery.isError ? (
            <Alert variant="error">
              {getApiError(aliasesQuery.error).message}
            </Alert>
          ) : filteredAliases.length === 0 ? (
            <Card className="p-10 text-center">
              <Shield className="mx-auto h-6 w-6 text-circuit-faint" aria-hidden="true" />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No aliases found
              </p>
              <p className="mt-1 text-xs text-circuit-muted">
                {canWrite
                  ? 'Add an alias to create an alternative name for a material concept.'
                  : 'Aliases will appear here once they are created.'}
              </p>
            </Card>
          ) : (
            <div className="space-y-2 p-3">
              {filteredAliases.map((alias) => (
                <Card
                  key={alias.id}
                  className={cn(
                    'cursor-pointer border-circuit-border/60 transition-colors hover:border-circuit-border-strong',
                  )}
                >
                  <div className="px-3 py-2.5">
                    <div className="flex items-center justify-between gap-2">
                      <div className="min-w-0">
                        <h4 className="font-semibold text-circuit-text truncate">
                          {alias.alias_name}
                        </h4>
                        <p className="text-[10px] text-circuit-muted truncate max-w-[150px]">
                          Concept: {alias.material_concept_id}
                        </p>
                      </div>
                      <div className="flex items-center gap-2">
                        <AliasStatusBadge isVerified={alias.is_verified} />
                        <Badge variant="neutral">
                          {alias.alias_type}
                        </Badge>
                      </div>
                    </div>
                    {alias.description && (
                      <p className="mt-1 text-[10px] text-circuit-muted truncate max-w-[200px]">
                        {alias.description}
                      </p>
                    )}
                    <div className="mt-2 flex items-center gap-2 text-[10px] text-circuit-faint">
                      <span>
                        {alias.is_verified ? 'Verified' : 'Unverified'} ·{' '}
                        {formatDateTime(alias.created_at)}
                      </span>
                      {alias.verified_by_user_id && (
                        <span>by {alias.verified_by_user_id.slice(0, 8)}…</span>
                      )}
                    </div>
                  </div>
                  <div className="pt-2 border-t border-circuit-border/60 flex items-center gap-2">
                    {canWrite && (
                      <Button
                                                variant="outline"
                        onClick={() => handleVerify(alias)}
                      >
                        {alias.is_verified ? (
                          <>
                            <Shield className="h-3.5 w-3.5" aria-hidden="true" />
                            Unverify
                          </>
                        ) : (
                          <>
                            <Check className="h-3.5 w-3.5" aria-hidden="true" />
                            Verify
                          </>
                        )}
                      </Button>
                    )}
                    {canWrite && (
                      <Button
                                                variant="ghost"
                        onClick={() => {
                          if (
                            window.confirm(
                              'Delete this alias? This cannot be undone.',
                            )
                          ) {
                            deleteAlias.mutate(alias.id);
                          }
                        }}
                      >
                        <Trash2 className="h-3.5 w-3.5" aria-hidden="true" />
                      </Button>
                    )}
                  </div>
                </Card>
              ))}
            </div>
          )}

          {showCreateForm && canWrite && (
            <Card className="mt-3 border-circuit-amber/30 bg-circuit-amber/[0.04]">
              <div className="px-4 py-3 border-b border-circuit-amber/60">
                <h4 className="text-xs font-semibold text-circuit-amber-dark">
                  Add material alias
                </h4>
              </div>
              <div className="p-3 space-y-3">
                {createError && <Alert variant="error">{createError}</Alert>}
                <form onSubmit={handleCreateSubmit} className="space-y-3">
                  <Input
                    label="Alias name"
                    value={aliasName}
                    onChange={(e) => setAliasName(e.target.value)}
                    placeholder="e.g. Fly Ash, Type F"
                    required
                  />
                  <div className="space-y-1.5">
                    <label className="text-xs font-medium text-circuit-muted">
                      Alias type
                    </label>
                    <select
                      value={aliasType}
                      onChange={(e) => setAliasType(e.target.value)}
                      className="field-input"
                    >
                      <option value="SYNONYM">Synonym</option>
                      <option value="TRADE_NAME">Trade name</option>
                      <option value="LEGACY_ID">Legacy identifier</option>
                      <option value="REGIONAL_NAME">Regional name</option>
                      <option value="OTHER">Other</option>
                    </select>
                  </div>
                  <Input
                    label="Description"
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Description of this alias"
                  />
                  <div className="flex gap-2 pt-2">
                    <Button
                      type="submit"
                                            variant="secondary"
                      isLoading={createAlias.isPending}
                    >
                      <Plus className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
                      Add alias
                    </Button>
                    <Button
                      type="button"
                                            variant="ghost"
                      onClick={() => setShowCreateForm(false)}
                    >
                      Cancel
                    </Button>
                  </div>
                </form>
              </div>
            </Card>
          )}
        </main>
      </div>
    </PageContainer>
  );
}

type AliasWithConcept = MaterialAlias & { conceptName?: string };
