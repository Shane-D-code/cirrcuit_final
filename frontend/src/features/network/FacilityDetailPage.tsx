import { useState } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft, Factory, MapPin, Network, Share2, Pencil } from 'lucide-react';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { Card } from '@/components/ui/Card';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { Alert } from '@/components/ui/Alert';
import { EmptyState } from '@/components/common/EmptyState';
import { DataTable } from '@/components/workspace/DataTable';
import { LoadingState } from '@/components/common/LoadingState';
import { DetailDrawer } from '@/components/workspace/DetailDrawer';
import { getApiError } from '@/utils/apiError';

export function FacilityDetailPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const { facilityId } = useParams<{ facilityId: string }>();
  const [graphOpen, setGraphOpen] = useState(false);
  const [editOpen, setEditOpen] = useState(false);
  const [editName, setEditName] = useState('');
  const [editCity, setEditCity] = useState('');
  const [editSector, setEditSector] = useState('');
  const [editStatus, setEditStatus] = useState('');
  const [editError, setEditError] = useState<string | null>(null);
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const [graphData, setGraphData] = useState<any>(null);

  const facilityQuery = useQuery({
    queryKey: ['network', 'facility', facilityId],
    queryFn: async () => {
      if (!facilityId) throw new Error('Missing facility ID');
      return knowledgeGraphService.getFacility(facilityId);
    },
    enabled: Boolean(facilityId),
  });

  const graphQuery = useQuery({
    queryKey: ['network', 'facility-graph', facilityId],
    queryFn: async () => {
      if (!facilityId) throw new Error('Missing facility ID');
      return knowledgeGraphService.getFacilityGraph(facilityId, 2);
    },
    enabled: Boolean(facilityId),
  });

  const facility = facilityQuery.data;

  const updateMutation = useMutation({
    mutationFn: (payload: Record<string, string>) =>
      knowledgeGraphService.updateFacility(facilityId!, payload),
    onSuccess: () => {
      setEditError(null);
      setEditOpen(false);
      queryClient.invalidateQueries({ queryKey: ['network'] });
      queryClient.invalidateQueries({ queryKey: ['knowledge-graph'] });
    },
    onError: (err) => {
      setEditError(getApiError(err).message);
    },
  });
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const nodes = (graphData?.nodes ?? []) as any[];
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const relationships = (graphData?.relationships ?? []) as any[];

  if (!facilityId) return null;
  if (facilityQuery.isLoading) {
    return <LoadingState label="Loading facility…" className="py-8" />;
  }
  if (facilityQuery.error) {
    return (
      <Card className="p-6 text-center">
        <p className="text-sm text-[#8a2a2a]">
          Facility not found or not visible to your organisation.
        </p>
      </Card>
    );
  }
  if (!facility) {
    return null;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center gap-2">
          <button
            onClick={() => navigate('/network/facilities')}
            className="flex items-center gap-1.5 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
          >
            <ArrowLeft className="h-3.5 w-3.5" aria-hidden="true" />
            Back to facilities
          </button>
        </div>
        <div className="flex items-center gap-2">
          <button
            onClick={() => {
              setEditName(facility.name ?? '');
              setEditCity(facility.city ?? '');
              setEditSector(facility.industrial_sector ?? '');
              setEditStatus(facility.status ?? 'ACTIVE');
              setEditError(null);
              setEditOpen((v) => !v);
            }}
            className="flex items-center gap-1.5 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
          >
            <Pencil className="h-3.5 w-3.5" aria-hidden="true" />
            Edit facility
          </button>
          <button
            onClick={() => {
              setGraphData(graphQuery.data ?? null);
              setGraphOpen(true);
            }}
            className="flex items-center gap-1.5 rounded-lg border border-circuit-border bg-circuit-card px-3 py-2 text-xs font-mono text-circuit-secondary transition-colors hover:bg-circuit-surface"
            title="View facility network graph"
          >
            <Share2 className="h-3.5 w-3.5" aria-hidden="true" />
            Network graph
          </button>
        </div>
      </div>

      {editOpen && (
        <Card className="p-5">
          <form
            onSubmit={(e) => {
              e.preventDefault();
              updateMutation.mutate({
                name: editName.trim(),
                city: editCity.trim(),
                industrial_sector: editSector.trim(),
                status: editStatus.trim() || 'ACTIVE',
              });
            }}
            className="space-y-3"
          >
            <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-text">
              Update facility
            </h3>
            {editError && <Alert variant="error" title="Update failed">{editError}</Alert>}
            <div className="grid gap-3 sm:grid-cols-2">
              <Input label="Name" value={editName} onChange={(e) => setEditName(e.target.value)} />
              <Input label="City" value={editCity} onChange={(e) => setEditCity(e.target.value)} />
              <Input label="Industrial sector" value={editSector} onChange={(e) => setEditSector(e.target.value)} />
              <Input label="Status" value={editStatus} onChange={(e) => setEditStatus(e.target.value)} />
            </div>
            <div className="flex items-center gap-2">
              <Button type="submit" size="sm" isLoading={updateMutation.isPending}>
                Save changes
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setEditOpen(false)}>
                Cancel
              </Button>
            </div>
          </form>
        </Card>
      )}

      <div className="grid gap-6 md:grid-cols-12 lg:grid-cols-[4fr_8fr]">
        <div className="md:col-span-4 lg:col-span-3 space-y-6">
          <Card className="p-5">
            <div className="flex items-center gap-3">
              <Factory className="h-6 w-6 text-circuit-secondary shrink-0" aria-hidden="true" />
              <h2 className="font-serif text-lg font-medium text-circuit-text">
                {facility.name}
              </h2>
            </div>
            <p className="mt-1 text-xs text-circuit-secondary break-all">
              {facility.id}
            </p>
            <dl className="mt-5 space-y-3 text-sm">
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Type
                </dt>
                <dd className="text-circuit-text">{facility.facility_type ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Sector
                </dt>
                <dd className="text-circuit-text">{facility.industrial_sector ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Location
                </dt>
                <dd className="text-circuit-text break-all">
                  {[facility.city, facility.state, facility.country]
                    .filter(Boolean)
                    .join(', ') || '—'}
                </dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Status
                </dt>
                <dd className="text-circuit-text">{facility.status}</dd>
              </div>
              <div className="flex justify-between">
                <dt className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-secondary">
                  Verification
                </dt>
                <dd className="text-circuit-text">{facility.verification_status}</dd>
              </div>
            </dl>
          </Card>

          <Card className="p-5">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary mb-4">
              Map position
            </h3>
            <div className="h-48 rounded-xl border border-circuit-border bg-circuit-surface flex items-center justify-center">
              <MapPin className="h-8 w-8 text-circuit-faint" aria-hidden="true" />
              <p className="text-xs text-circuit-faint">
                {facility.latitude != null && facility.longitude != null
                  ? `${facility.latitude.toFixed(4)}, ${facility.longitude.toFixed(4)}`
                  : 'No coordinates recorded'}
              </p>
            </div>
          </Card>
        </div>

        <div className="md:col-span-8 lg:col-span-9 space-y-6">
          <Card className="p-0 overflow-hidden">
            <div className="border-b border-circuit-border/70 px-5 py-4 flex items-center justify-between">
              <div className="flex items-center gap-2">
                <Network className="h-4 w-4 text-circuit-secondary" aria-hidden="true" />
                <h3 className="text-xs font-semibold uppercase tracking-wider text-circuit-secondary">
                  Facility neighbourhood
                </h3>
              </div>
              <p className="mt-0.5 text-sm text-circuit-secondary">
                Connected organisations, processes and materials.
              </p>
            </div>
            <div className="overflow-auto">
              {graphQuery.isPending ? (
                <div className="h-64 flex items-center justify-center">
                  <LoadingState label="Loading neighbourhood…" />
                </div>
              ) : graphQuery.isError ? (
                <div className="p-6 text-center">
                  <p className="text-sm text-[#8a2a2a]">
                    Unable to load neighbourhood: {graphQuery.error?.message}
                  </p>
                </div>
              ) : nodes.length === 0 ? (
                <div className="p-6 text-center">
                  <EmptyState
                    compact
                    icon={Network}
                    title="No connections"
                    description="This facility has no connected records yet."
                  />
                </div>
              ) : (
                <DataTable
                  columns={[
                    {
                      key: 'entity_type',
                      label: 'Connected entity',
                      render: (_v, row) => {
                        const node = nodes.find((n) => n.node_id === row.target_node_id);
                        return (
                          <span className="text-sm font-medium text-circuit-text truncate max-w-[160px]">
                            {node?.display_name || row.target_node_id || '—'}
                          </span>
                        );
                      },
                    },
                    {
                      key: 'relationship_type',
                      label: 'Relationship',
                      render: (_v, row) => (
                        <span className="text-sm font-mono text-circuit-secondary">
                          {row.relationship_type}
                        </span>
                      ),
                    },
                    {
                      key: 'relationship_status',
                      label: 'Status',
                      render: (_v, row) => (
                        <Badge variant="neutral" className="text-[10px]">
                          {row.relationship_status}
                        </Badge>
                      ),
                    },
                  ]}
                  data={relationships}
                  getRowKey={(row) => (row as { id: string }).id}
                />
              )}
            </div>
          </Card>
        </div>
      </div>

      {graphOpen && graphData && (
        <DetailDrawer
          open={true}
          onClose={() => setGraphOpen(false)}
          title={`${facility.name} — network graph`}
          icon={Network}
        >
          <div className="space-y-4">
            <p className="text-sm text-circuit-secondary">
              {graphData.node_count} nodes and {graphData.relationship_count} relationships within depth
              {graphData.max_depth}.
            </p>
            <DataTable
              columns={[
                {
                  key: 'entity_type',
                  label: 'Node',
                  render: (_v, row) => (
                    <span className="text-sm font-medium text-circuit-text">
                      {row.display_name}
                    </span>
                  ),
                },
                {
                  key: 'depth',
                  label: 'Depth',
                  render: (_v, row) => (
                    <span className="text-sm font-mono text-circuit-secondary">
                      {row.depth}
                    </span>
                  ),
                },
              ]}
              data={graphData.nodes}
              getRowKey={(row) => (row as { node_id: string }).node_id}
            />
          </div>
        </DetailDrawer>
      )}
    </div>
  );
}
