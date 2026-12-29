import { useEffect, useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus } from 'lucide-react';
import { PageHeader } from '@/components/layout/PageHeader';
import { Breadcrumbs } from '@/components/layout/Breadcrumbs';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Select } from '@/components/ui/Select';
import { Alert } from '@/components/ui/Alert';
import { EmptyState } from '@/components/common/EmptyState';
import { LoadingState } from '@/components/common/LoadingState';
import { policyService } from './api.service';
import { getApiError } from '@/utils/apiError';

const OBLIGATION_CATEGORIES = [
  'STORAGE',
  'DISPOSAL',
  'TRANSPORT',
  'REPORTING',
  'PERMIT',
  'MONITORING',
  'RECORD_KEEPING',
  'TRAINING',
  'OTHER',
] as const;

const SEVERITY_LEVELS = ['CRITICAL', 'HIGH', 'MEDIUM', 'LOW'] as const;

export function ObligationExplorerPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const queryClient = useQueryClient();

  const [showCreateForm, setShowCreateForm] = useState(
    location.pathname.endsWith('/obligations/new'),
  );
  const [obligationId, setObligationId] = useState('');
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [category, setCategory] = useState<(typeof OBLIGATION_CATEGORIES)[number]>('REPORTING');
  const [severity, setSeverity] = useState<(typeof SEVERITY_LEVELS)[number]>('MEDIUM');
  const [authorityId, setAuthorityId] = useState('');
  const [intendedApplication, setIntendedApplication] = useState('');
  const [formError, setFormError] = useState<string | null>(null);

  useEffect(() => {
    if (location.pathname.endsWith('/obligations/new')) {
      setShowCreateForm(true);
    }
  }, [location.pathname]);

  const obligationsQuery = useQuery({
    queryKey: ['policy', 'obligations'],
    queryFn: () => policyService.listObligations({ limit: 100 }),
    staleTime: 15_000,
  });

  const authoritiesQuery = useQuery({
    queryKey: ['policy', 'authorities'],
    queryFn: () => policyService.listAuthorities({ limit: 100 }),
    staleTime: 30_000,
  });

  const createMutation = useMutation({
    mutationFn: policyService.createObligation,
    onSuccess: () => {
      setFormError(null);
      setObligationId('');
      setTitle('');
      setDescription('');
      setIntendedApplication('');
      setShowCreateForm(false);
      queryClient.invalidateQueries({ queryKey: ['policy', 'obligations'] });
      if (location.pathname.endsWith('/obligations/new')) {
        navigate('/compliance/obligations');
      }
    },
    onError: (err) => {
      setFormError(getApiError(err).message);
    },
  });

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setFormError(null);
    if (!obligationId.trim() || !title.trim()) {
      setFormError('Obligation ID and title are required.');
      return;
    }
    createMutation.mutate({
      obligation_id: obligationId.trim(),
      title: title.trim(),
      description: description.trim() || null,
      obligation_category: category,
      severity_classification: severity,
      source_authority_id: authorityId || null,
      intended_application: intendedApplication.trim() || null,
    });
  };

  const STATUS_CLASSES: Record<string, string> = {
    DRAFT: 'bg-circuit-surface text-circuit-muted',
    EXTRACTION_PENDING: 'bg-circuit-dusty-blue-light text-circuit-dusty-blue-dark',
    UNDER_REVIEW: 'bg-circuit-amber-light text-circuit-amber-dark',
    APPROVED: 'bg-circuit-sage-light text-circuit-sage-dark',
    ACTIVE: 'bg-circuit-sage-light text-circuit-sage-dark',
    SUPERSEDED: 'bg-circuit-surface text-circuit-muted',
    WITHDRAWN: 'bg-circuit-error-light text-circuit-error',
    EXPIRED: 'bg-circuit-amber-light text-circuit-amber-dark',
    REJECTED: 'bg-circuit-error-light text-circuit-error',
  };

  const obligations = obligationsQuery.data ?? [];
  const authorities = authoritiesQuery.data ?? [];

  if (obligationsQuery.isPending) {
    return <LoadingState label="Loading obligations…" className="py-8" />;
  }

  return (
    <div className="space-y-6">
      <PageHeader
        breadcrumb={<Breadcrumbs />}
        eyebrow="Policy Intelligence"
        accent="amber"
        title="Obligation Explorer"
        description={
          "Structured regulatory obligations derived from verified policy clauses. " +
          "Obligations are not created automatically; each requires human review and approval."
        }
        actions={
          <Button onClick={() => setShowCreateForm((v) => !v)}>
            <Plus className="h-4 w-4 mr-1" />
            Create Obligation
          </Button>
        }
      />

      {showCreateForm && (
        <Card className="p-5">
          <form onSubmit={handleSubmit} className="space-y-4">
            <h3 className="text-sm font-semibold text-circuit-text">New regulatory obligation</h3>
            {formError && <Alert variant="error" title="Unable to create obligation">{formError}</Alert>}
            <div className="grid gap-3 sm:grid-cols-2">
              <Input
                id="obligation-id"
                label="Obligation ID *"
                placeholder="e.g. OBL-CPCB-SLAG-001"
                value={obligationId}
                onChange={(e) => setObligationId(e.target.value)}
              />
              <Input
                id="obligation-title"
                label="Title *"
                placeholder="e.g. Submit quarterly slag utilisation return"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
              />
              <Select
                id="obligation-category"
                label="Category *"
                value={category}
                onChange={(e) => setCategory(e.target.value as (typeof OBLIGATION_CATEGORIES)[number])}
              >
                {OBLIGATION_CATEGORIES.map((c) => (
                  <option key={c} value={c}>{c}</option>
                ))}
              </Select>
              <Select
                id="obligation-severity"
                label="Severity"
                value={severity}
                onChange={(e) => setSeverity(e.target.value as (typeof SEVERITY_LEVELS)[number])}
              >
                {SEVERITY_LEVELS.map((s) => (
                  <option key={s} value={s}>{s}</option>
                ))}
              </Select>
              <Select
                id="obligation-authority"
                label="Issuing authority"
                value={authorityId}
                onChange={(e) => setAuthorityId(e.target.value)}
              >
                <option value="">None / unspecified</option>
                {authorities.map((a) => (
                  <option key={a.id} value={a.id}>{a.name}</option>
                ))}
              </Select>
              <Input
                id="obligation-application"
                label="Intended application"
                placeholder="e.g. Road construction aggregate"
                value={intendedApplication}
                onChange={(e) => setIntendedApplication(e.target.value)}
              />
            </div>
            <Input
              id="obligation-description"
              label="Description"
              value={description}
              onChange={(e) => setDescription(e.target.value)}
            />
            <div className="flex items-center gap-2">
              <Button type="submit" isLoading={createMutation.isPending}>
                Save obligation
              </Button>
              <Button
                type="button"
                variant="ghost"
                onClick={() => {
                  setShowCreateForm(false);
                  if (location.pathname.endsWith('/obligations/new')) {
                    navigate('/compliance/obligations');
                  }
                }}
              >
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      {obligations.length === 0 ? (
        <EmptyState
          title="No obligations yet"
          description="Create your first regulatory obligation from a verified policy clause."
          action={
            <Button onClick={() => setShowCreateForm(true)}>Create Obligation</Button>
          }
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-sm text-left">
            <thead>
              <tr className="border-b border-circuit-border/60">
                <th className="pb-3 font-medium text-circuit-secondary">Obligation ID</th>
                <th className="pb-3 font-medium text-circuit-secondary">Title</th>
                <th className="pb-3 font-medium text-circuit-secondary">Category</th>
                <th className="pb-3 font-medium text-circuit-secondary">Severity</th>
                <th className="pb-3 font-medium text-circuit-secondary">State</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-circuit-border/40">
              {obligations.map((o) => (
                <tr
                  key={o.id}
                  onClick={() => navigate(`/compliance/obligations/${o.id}`)}
                  className="cursor-pointer hover:bg-circuit-surface/50 transition-colors"
                >
                  <td className="py-3 font-mono">{o.obligation_id}</td>
                  <td className="py-3">{o.title}</td>
                  <td className="py-3 capitalize">{o.obligation_category}</td>
                  <td className="py-3">
                    <Badge>{o.severity_classification}</Badge>
                  </td>
                  <td className="py-3">
                    <Badge className={STATUS_CLASSES[o.approval_state] || ''}>
                      {o.approval_state}
                    </Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
