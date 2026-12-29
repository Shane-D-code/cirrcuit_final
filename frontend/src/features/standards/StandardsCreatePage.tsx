import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ArrowLeft } from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { PageContainer } from '@/components/layout/PageContainer';
import { standardsService } from './api.service';
import { getApiError } from '@/utils/apiError';

export function StandardsCreatePage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const [standardId, setStandardId] = useState('');
  const [title, setTitle] = useState('');
  const [publisher, setPublisher] = useState('');
  const [jurisdiction, setJurisdiction] = useState('');
  const [industry, setIndustry] = useState('');
  const [materialCategory, setMaterialCategory] = useState('');
  const [applicationCategory, setApplicationCategory] = useState('');
  const [sourceReference, setSourceReference] = useState('');
  const [apiError, setApiError] = useState<string | null>(null);

  const createMutation = useMutation({
    mutationFn: standardsService.createStandard,
    onSuccess: (standard) => {
      queryClient.invalidateQueries({ queryKey: ['standards'] });
      navigate(`/compliance/standards/${standard.id}`);
    },
  });

  const onSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setApiError(null);
    if (!standardId.trim() || !title.trim()) {
      setApiError('Standard identifier and title are required.');
      return;
    }
    try {
      await createMutation.mutateAsync({
        standard_id: standardId.trim(),
        title: title.trim(),
        publisher: publisher.trim() || null,
        jurisdiction: jurisdiction.trim() || null,
        industry: industry.trim() || null,
        material_category: materialCategory.trim() || null,
        application_category: applicationCategory.trim() || null,
        source_reference: sourceReference.trim() || null,
        verification_status: 'unverified',
        status: 'DRAFT',
        is_global_reference: false,
      });
    } catch (error) {
      setApiError(getApiError(error).message);
    }
  };

  return (
    <PageContainer className="space-y-6 max-w-2xl">
      <section className="relative overflow-hidden rounded-2xl border border-circuit-border bg-gradient-to-br from-[#0a2017] via-circuit-surface to-[#07110d] p-5 shadow-panel sm:p-7">
        <div className="pointer-events-none absolute inset-0 surface-grid opacity-30" />
        <div className="flex items-start gap-3">
          <Button
            variant="secondary"
            size="sm"
            onClick={() => navigate('/compliance/standards/library')}
          >
            <ArrowLeft className="h-3.5 w-3.5 mr-1" aria-hidden="true" />
            Back to library
          </Button>
          <div>
            <h1 className="text-sm font-semibold text-circuit-text tracking-tight">
              Create standard
            </h1>
            <p className="text-xs text-circuit-muted">
              Register a governed standard so its clauses can back application
              requirements and suitability assessments.
            </p>
          </div>
        </div>
      </section>

      {apiError && <Alert variant="error" title="Unable to create standard">{apiError}</Alert>}

      <Card>
        <form onSubmit={onSubmit} className="px-4 py-4 space-y-4 noValidate">
          <div className="space-y-3">
            <Input
              id="create-standard-id"
              label="Standard identifier *"
              hint="For example ASTM C618 or EN 13285"
              value={standardId}
              onChange={(e) => setStandardId(e.target.value)}
            />
            <Input
              id="create-title"
              label="Title *"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
            />
            <Input
              id="create-publisher"
              label="Publisher"
              value={publisher}
              onChange={(e) => setPublisher(e.target.value)}
            />
            <Input
              id="create-jurisdiction"
              label="Jurisdiction"
              value={jurisdiction}
              onChange={(e) => setJurisdiction(e.target.value)}
            />
            <Input
              id="create-industry"
              label="Industry"
              value={industry}
              onChange={(e) => setIndustry(e.target.value)}
            />
            <Input
              id="create-material-category"
              label="Material category"
              value={materialCategory}
              onChange={(e) => setMaterialCategory(e.target.value)}
            />
            <Input
              id="create-application-category"
              label="Application category"
              value={applicationCategory}
              onChange={(e) => setApplicationCategory(e.target.value)}
            />
            <Input
              id="create-source-reference"
              label="Source reference (URL or document)"
              value={sourceReference}
              onChange={(e) => setSourceReference(e.target.value)}
            />
          </div>
          <div className="pt-2">
            <Button type="submit" isLoading={createMutation.isPending}>
              {createMutation.isPending ? 'Creating…' : 'Create standard'}
            </Button>
          </div>
        </form>
      </Card>
    </PageContainer>
  );
}
