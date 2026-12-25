import { useState, type FormEvent, type ReactNode } from 'react';
import { useMutation, useQueryClient } from '@tanstack/react-query';
import {
  Check,
  ChevronDown,
  ChevronUp,
  FileText,
  FlaskConical,
  Gauge,
  Link2,
  ListTree,
  Plus,
  Thermometer,
  X,
} from 'lucide-react';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { useAuthStore } from '@/stores/authStore';
import type {
  MaterialProfileRead,
  MaterialPropertyObservationRead,
  MeasurementConditionCreateInput,
  ObservationCreateInput,
  ObservationStatus,
  PropertyDefinition,
} from '@/types/material-intelligence';
import { getApiError } from '@/utils/apiError';
import { cn } from '@/utils/cn';
import { materialIntelligenceService } from '../api.service';
import {
  formatBasis,
  formatDateTime,
  formatMeasurement,
  formatNumber,
  observationStatusLabel,
  observationStatusTone,
} from '../utils';

interface ScientificPropertyViewerProps {
  profile: MaterialProfileRead;
  observations: MaterialPropertyObservationRead[];
  propertyDefinitions: PropertyDefinition[];
  selectedObservationId: string | null;
  onSelectObservation: (observationId: string) => void;
  onDataChanged: () => void;
}

interface ObservationFormState {
  property_definition_id: string;
  property_name: string;
  raw_value: string;
  raw_unit: string;
  canonical_unit: string;
  numeric_value: string;
  normalised_value: string;
  text_value: string;
  boolean_value: '' | 'true' | 'false';
  measurement_basis: string;
  measurement_method: string;
  test_standard: string;
  sample_identifier: string;
  observed_at: string;
  facility_reference: string;
  source_type: string;
  evidence_record_id: string;
  extraction_version_id: string;
  confidence_score: string;
  observation_status: ObservationStatus;
}

const EMPTY_OBSERVATION_FORM: ObservationFormState = {
  property_definition_id: '',
  property_name: '',
  raw_value: '',
  raw_unit: '',
  canonical_unit: '',
  numeric_value: '',
  normalised_value: '',
  text_value: '',
  boolean_value: '',
  measurement_basis: 'dry',
  measurement_method: '',
  test_standard: '',
  sample_identifier: '',
  observed_at: '',
  facility_reference: '',
  source_type: '',
  evidence_record_id: '',
  extraction_version_id: '',
  confidence_score: '',
  observation_status: 'UNVERIFIED',
};

interface ConditionFormState {
  temperature_celsius: string;
  pressure_pa: string;
  dry_wet_basis: string;
  moisture_basis: string;
  sample_preparation: string;
  test_method: string;
  testing_standard: string;
  instrument_or_laboratory: string;
  measurement_duration_minutes: string;
  environmental_conditions: string;
}

const EMPTY_CONDITION_FORM: ConditionFormState = {
  temperature_celsius: '',
  pressure_pa: '',
  dry_wet_basis: '',
  moisture_basis: '',
  sample_preparation: '',
  test_method: '',
  testing_standard: '',
  instrument_or_laboratory: '',
  measurement_duration_minutes: '',
  environmental_conditions: '',
};

function parseOptionalNumber(
  raw: string,
  label: string,
): { value: number | null; error: string | null } {
  if (!raw.trim()) return { value: null, error: null };
  const parsed = Number(raw);
  if (Number.isNaN(parsed)) {
    return { value: null, error: `${label} must be a valid number.` };
  }
  return { value: parsed, error: null };
}

function optionalText(value: string): string | null {
  return value.trim() ? value.trim() : null;
}

function provenanceStatus(observation: MaterialPropertyObservationRead): {
  label: string;
  tone: 'emerald' | 'amber' | 'neutral';
} {
  if (observation.evidence_record_id && observation.extraction_version_id) {
    return { label: 'Evidence + extraction linked', tone: 'emerald' };
  }
  if (observation.evidence_record_id) {
    return { label: 'Evidence linked', tone: 'emerald' };
  }
  if (observation.extraction_version_id || observation.source_type) {
    return { label: 'Partial provenance', tone: 'amber' };
  }
  return { label: 'No provenance link', tone: 'neutral' };
}

function DetailRow({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <div className="flex min-w-0 flex-col gap-1 border-b border-circuit-border/50 py-2 last:border-b-0 sm:flex-row sm:items-start sm:justify-between sm:gap-4">
      <dt className="shrink-0 text-xs font-medium uppercase tracking-wide text-circuit-faint">
        {label}
      </dt>
      <dd className="min-w-0 break-words text-right font-mono text-xs text-circuit-text sm:text-right">
        {children}
      </dd>
    </div>
  );
}

function MeasurementConditionPanel({
  observation,
  onDataChanged,
}: {
  observation: MaterialPropertyObservationRead;
  onDataChanged: () => void;
}) {
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState<ConditionFormState>(EMPTY_CONDITION_FORM);
  const [error, setError] = useState<string | null>(null);

  const mutation = useMutation({
    mutationFn: (payload: MeasurementConditionCreateInput) =>
      materialIntelligenceService.createMeasurementCondition(observation.id, payload),
    onSuccess: () => {
      setForm(EMPTY_CONDITION_FORM);
      setShowForm(false);
      setError(null);
      onDataChanged();
    },
    onError: (err) => setError(getApiError(err).message),
  });

  const condition = observation.measurement_condition;

  const handleSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError(null);
    const temperature = parseOptionalNumber(form.temperature_celsius, 'Temperature');
    const pressure = parseOptionalNumber(form.pressure_pa, 'Pressure');
    const duration = parseOptionalNumber(
      form.measurement_duration_minutes,
      'Duration',
    );
    const parseError = temperature.error || pressure.error || duration.error;
    if (parseError) {
      setError(parseError);
      return;
    }
    mutation.mutate({
      temperature_celsius: temperature.value,
      pressure_pa: pressure.value,
      dry_wet_basis: optionalText(form.dry_wet_basis),
      moisture_basis: optionalText(form.moisture_basis),
      sample_preparation: optionalText(form.sample_preparation),
      test_method: optionalText(form.test_method),
      testing_standard: optionalText(form.testing_standard),
      instrument_or_laboratory: optionalText(form.instrument_or_laboratory),
      measurement_duration_minutes: duration.value,
      environmental_conditions: optionalText(form.environmental_conditions),
    });
  };

  return (
    <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <Thermometer className="h-4 w-4 text-circuit-cyan" aria-hidden="true" />
          <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
            Measurement conditions
          </h4>
        </div>
        {canWrite && !condition ? (
          <Button
            size="sm"
            variant="secondary"
            onClick={() => setShowForm((prev) => !prev)}
          >
            {showForm ? (
              <X className="h-3.5 w-3.5" aria-hidden="true" />
            ) : (
              <Plus className="h-3.5 w-3.5" aria-hidden="true" />
            )}
            {showForm ? 'Cancel' : 'Add conditions'}
          </Button>
        ) : null}
      </div>

      {condition ? (
        <dl className="mt-2 grid gap-x-5 gap-y-1 text-xs sm:grid-cols-2">
          <div>
            <dt className="text-circuit-faint">Temperature</dt>
            <dd className="font-mono text-circuit-text">
              {condition.temperature_celsius !== null
                ? `${formatNumber(condition.temperature_celsius, 2)} °C`
                : '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Pressure</dt>
            <dd className="font-mono text-circuit-text">
              {condition.pressure_pa !== null
                ? `${formatNumber(condition.pressure_pa, 2)} Pa`
                : '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Dry / wet basis</dt>
            <dd className="font-mono text-circuit-text">
              {condition.dry_wet_basis || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Moisture basis</dt>
            <dd className="font-mono text-circuit-text">
              {condition.moisture_basis || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Sample preparation</dt>
            <dd className="text-circuit-text">{condition.sample_preparation || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Particle size fraction</dt>
            <dd className="font-mono text-circuit-text">
              {condition.particle_size_fraction || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Test method</dt>
            <dd className="text-circuit-text">{condition.test_method || '—'}</dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Testing standard</dt>
            <dd className="font-mono text-circuit-text">
              {condition.testing_standard || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Instrument / laboratory</dt>
            <dd className="text-circuit-text">
              {condition.instrument_or_laboratory || '—'}
            </dd>
          </div>
          <div>
            <dt className="text-circuit-faint">Duration</dt>
            <dd className="font-mono text-circuit-text">
              {condition.measurement_duration_minutes !== null
                ? `${formatNumber(condition.measurement_duration_minutes, 2)} min`
                : '—'}
            </dd>
          </div>
          <div className="sm:col-span-2">
            <dt className="text-circuit-faint">Environmental conditions</dt>
            <dd className="text-circuit-text">
              {condition.environmental_conditions || '—'}
            </dd>
          </div>
        </dl>
      ) : (
        <p className="mt-2 text-xs text-circuit-muted">
          No measurement conditions recorded for this observation.
        </p>
      )}

      {showForm && canWrite && !condition ? (
        <form onSubmit={handleSubmit} className="mt-3 space-y-3 border-t border-circuit-border/70 pt-3">
          {error ? <Alert variant="error">{error}</Alert> : null}
          <div className="grid gap-3 sm:grid-cols-2">
            <Input
              label="Temperature (°C)"
              type="number"
              step="any"
              value={form.temperature_celsius}
              onChange={(event) =>
                setForm((prev) => ({
                  ...prev,
                  temperature_celsius: event.target.value,
                }))
              }
            />
            <Input
              label="Pressure (Pa)"
              type="number"
              step="any"
              value={form.pressure_pa}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, pressure_pa: event.target.value }))
              }
            />
            <Input
              label="Dry / wet basis"
              value={form.dry_wet_basis}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, dry_wet_basis: event.target.value }))
              }
              placeholder="dry"
            />
            <Input
              label="Moisture basis"
              value={form.moisture_basis}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, moisture_basis: event.target.value }))
              }
              placeholder="dry"
            />
            <Input
              label="Test method"
              value={form.test_method}
              onChange={(event) =>
                setForm((prev) => ({ ...prev, test_method: event.target.value }))
              }
              placeholder="Oven drying"
            />
            <Input
              label="Testing standard"
              value={form.testing_standard}
              onChange={(event) =>
                setForm((prev) => ({
                  ...prev,
                  testing_standard: event.target.value,
                }))
              }
              placeholder="ASTM D2216"
            />
            <Input
              label="Instrument / laboratory"
              value={form.instrument_or_laboratory}
              onChange={(event) =>
                setForm((prev) => ({
                  ...prev,
                  instrument_or_laboratory: event.target.value,
                }))
              }
            />
            <Input
              label="Duration (minutes)"
              type="number"
              step="any"
              value={form.measurement_duration_minutes}
              onChange={(event) =>
                setForm((prev) => ({
                  ...prev,
                  measurement_duration_minutes: event.target.value,
                }))
              }
            />
          </div>
          <Input
            label="Sample preparation"
            value={form.sample_preparation}
            onChange={(event) =>
              setForm((prev) => ({
                ...prev,
                sample_preparation: event.target.value,
              }))
            }
            placeholder="Oven dried at 105 °C for 24 h"
          />
          <Textarea
            label="Environmental conditions"
            value={form.environmental_conditions}
            onChange={(event) =>
              setForm((prev) => ({
                ...prev,
                environmental_conditions: event.target.value,
              }))
            }
            placeholder="Laboratory ambient conditions, humidity…"
          />
          <Button type="submit" size="sm" isLoading={mutation.isPending}>
            Save measurement conditions
          </Button>
        </form>
      ) : null}
    </div>
  );
}

export function ScientificPropertyViewer({
  profile,
  observations,
  propertyDefinitions,
  selectedObservationId,
  onSelectObservation,
  onDataChanged,
}: ScientificPropertyViewerProps) {
  const queryClient = useQueryClient();
  const canWrite = useAuthStore((state) => {
    const role = state.user?.role;
    return role === 'ADMIN' || role === 'ANALYST' || role === 'OPERATOR';
  });

  const [showObservationForm, setShowObservationForm] = useState(false);
  const [observationError, setObservationError] = useState<string | null>(null);
  const [form, setForm] = useState<ObservationFormState>(EMPTY_OBSERVATION_FORM);

  const [showDefinitionForm, setShowDefinitionForm] = useState(false);
  const [definitionError, setDefinitionError] = useState<string | null>(null);
  const [definitionForm, setDefinitionForm] = useState({
    property_code: '',
    preferred_name: '',
    property_category: 'physical',
    data_type: 'NUMERIC',
    canonical_unit: '',
    measurement_dimension: 'ratio',
  });

  const createObservationMutation = useMutation({
    mutationFn: (payload: ObservationCreateInput) =>
      materialIntelligenceService.createObservation(profile.id, payload),
    onSuccess: (created) => {
      setObservationError(null);
      setForm(EMPTY_OBSERVATION_FORM);
      setShowObservationForm(false);
      onDataChanged();
      onSelectObservation(created.id);
    },
    onError: (error) => setObservationError(getApiError(error).message),
  });

  const createDefinitionMutation = useMutation({
    mutationFn: materialIntelligenceService.createPropertyDefinition,
    onSuccess: (created) => {
      setDefinitionError(null);
      setDefinitionForm({
        property_code: '',
        preferred_name: '',
        property_category: 'physical',
        data_type: 'NUMERIC',
        canonical_unit: '',
        measurement_dimension: 'ratio',
      });
      setShowDefinitionForm(false);
      void queryClient.invalidateQueries({
        queryKey: ['material-intelligence', 'property-definitions'],
      });
      setForm((prev) => ({
        ...prev,
        property_definition_id: created.id,
        property_name: created.preferred_name,
        canonical_unit: created.canonical_unit || '',
        raw_unit: prev.raw_unit || created.canonical_unit || '',
      }));
    },
    onError: (error) => setDefinitionError(getApiError(error).message),
  });

  const selectedDefinitionId =
    form.property_definition_id || propertyDefinitions[0]?.id || '';
  const selectedDefinition = propertyDefinitions.find(
    (definition) => definition.id === selectedDefinitionId,
  );

  const effectivePropertyName =
    form.property_name.trim() || selectedDefinition?.preferred_name || '';
  const effectiveCanonicalUnit =
    form.canonical_unit.trim() || selectedDefinition?.canonical_unit || '';

  const handleObservationSubmit = (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setObservationError(null);

    if (!selectedDefinitionId) {
      setObservationError('Select a property definition or create one first.');
      return;
    }
    if (!effectivePropertyName) {
      setObservationError('Property name is required.');
      return;
    }
    if (!form.raw_value.trim()) {
      setObservationError('Raw value is required.');
      return;
    }

    const numeric = parseOptionalNumber(form.numeric_value, 'Numeric value');
    const normalised = parseOptionalNumber(
      form.normalised_value,
      'Normalised value',
    );
    const confidence = parseOptionalNumber(form.confidence_score, 'Confidence score');
    const parseError = numeric.error || normalised.error || confidence.error;
    if (parseError) {
      setObservationError(parseError);
      return;
    }

    let observedAt: string | null = null;
    if (form.observed_at) {
      const date = new Date(form.observed_at);
      if (Number.isNaN(date.getTime())) {
        setObservationError('Observed date/time is invalid.');
        return;
      }
      observedAt = date.toISOString();
    }

    let booleanValue: boolean | null = null;
    if (form.boolean_value === 'true') booleanValue = true;
    if (form.boolean_value === 'false') booleanValue = false;

    const payload: ObservationCreateInput = {
      material_profile_id: profile.id,
      material_concept_id: profile.material_concept_id,
      property_definition_id: selectedDefinitionId,
      property_name: effectivePropertyName,
      raw_value: form.raw_value.trim(),
      numeric_value: numeric.value,
      normalised_value: normalised.value,
      text_value: optionalText(form.text_value),
      boolean_value: booleanValue,
      raw_unit: optionalText(form.raw_unit),
      canonical_unit: optionalText(effectiveCanonicalUnit),
      measurement_basis: optionalText(form.measurement_basis),
      measurement_method: optionalText(form.measurement_method),
      test_standard: optionalText(form.test_standard),
      sample_identifier: optionalText(form.sample_identifier),
      observed_at: observedAt,
      facility_reference: optionalText(form.facility_reference),
      source_type: optionalText(form.source_type),
      evidence_record_id: optionalText(form.evidence_record_id),
      extraction_version_id: optionalText(form.extraction_version_id),
      confidence_score: confidence.value,
      observation_status: form.observation_status,
    };

    createObservationMutation.mutate(payload);
  };

  const handleDefinitionSubmit = () => {
    setDefinitionError(null);
    if (
      !definitionForm.property_code.trim() ||
      !definitionForm.preferred_name.trim()
    ) {
      setDefinitionError('Property code and preferred name are required.');
      return;
    }
    createDefinitionMutation.mutate({
      property_code: definitionForm.property_code.trim(),
      preferred_name: definitionForm.preferred_name.trim(),
      property_category: definitionForm.property_category,
      data_type: definitionForm.data_type,
      canonical_unit: optionalText(definitionForm.canonical_unit),
      measurement_dimension: definitionForm.measurement_dimension || 'dimensionless',
    });
  };

  return (
    <div className="space-y-4">
      <Card className="overflow-hidden">
        <div className="flex flex-wrap items-start justify-between gap-3 border-b border-circuit-border/80 px-4 py-4 sm:px-5">
          <div className="min-w-0">
            <p className="eyebrow">Scientific property viewer</p>
            <h2 className="mt-1 truncate text-base font-semibold tracking-tight text-circuit-text">
              {profile.profile_name}
            </h2>
            <div className="mt-2 flex flex-wrap gap-1.5">
              <Badge variant="cyan">Raw + normalised values</Badge>
              <Badge variant="neutral">
                {observations.length} observation{observations.length === 1 ? '' : 's'}
              </Badge>
            </div>
          </div>
          {canWrite ? (
            <Button
              size="sm"
              variant={showObservationForm ? 'secondary' : 'primary'}
              onClick={() => setShowObservationForm((prev) => !prev)}
            >
              {showObservationForm ? (
                <X className="h-3.5 w-3.5" aria-hidden="true" />
              ) : (
                <Plus className="h-3.5 w-3.5" aria-hidden="true" />
              )}
              {showObservationForm ? 'Close' : 'New observation'}
            </Button>
          ) : null}
        </div>

        {showObservationForm && canWrite ? (
          <div className="border-b border-circuit-border/80 bg-circuit-void/35 px-4 py-4 sm:px-5">
            <form onSubmit={handleObservationSubmit} className="space-y-4" noValidate>
              {observationError ? <Alert variant="error">{observationError}</Alert> : null}

              <div className="space-y-1.5">
                <div className="flex items-center justify-between gap-2">
                  <label htmlFor="observation-property-definition" className="field-label">
                    Property definition
                  </label>
                  <button
                    type="button"
                    className="text-[11px] font-medium text-circuit-emerald underline-offset-2 hover:underline"
                    onClick={() => setShowDefinitionForm((prev) => !prev)}
                  >
                    {showDefinitionForm
                      ? 'Cancel new definition'
                      : 'New property definition'}
                  </button>
                </div>
                {propertyDefinitions.length === 0 ? (
                  <p className="rounded-lg border border-dashed border-circuit-border-strong px-3 py-2 text-xs text-circuit-muted">
                    No property definitions exist yet. Create one below to record an observation.
                  </p>
                ) : (
                  <select
                    id="observation-property-definition"
                    className="field-input"
                    value={selectedDefinitionId}
                    onChange={(event) => {
                      const definitionId = event.target.value;
                      const definition = propertyDefinitions.find(
                        (item) => item.id === definitionId,
                      );
                      setForm((prev) => ({
                        ...prev,
                        property_definition_id: definitionId,
                        property_name: definition?.preferred_name ?? prev.property_name,
                        canonical_unit:
                          definition?.canonical_unit ?? prev.canonical_unit,
                        raw_unit: prev.raw_unit || definition?.canonical_unit || '',
                      }));
                    }}
                  >
                    {propertyDefinitions.map((definition) => (
                      <option key={definition.id} value={definition.id}>
                        {definition.preferred_name} ({definition.property_code})
                      </option>
                    ))}
                  </select>
                )}
              </div>

              {showDefinitionForm ? (
                <div className="space-y-3 rounded-lg border border-circuit-border bg-circuit-raised/40 p-3">
                  <p className="text-xs font-semibold text-circuit-text">
                    Create property definition
                  </p>
                  {definitionError ? (
                    <Alert variant="error">{definitionError}</Alert>
                  ) : null}
                  <div className="grid gap-3 sm:grid-cols-2">
                    <Input
                      label="Property code"
                      value={definitionForm.property_code}
                      onChange={(event) =>
                        setDefinitionForm((prev) => ({
                          ...prev,
                          property_code: event.target.value,
                        }))
                      }
                      placeholder="MOISTURE_CONTENT"
                    />
                    <Input
                      label="Preferred name"
                      value={definitionForm.preferred_name}
                      onChange={(event) =>
                        setDefinitionForm((prev) => ({
                          ...prev,
                          preferred_name: event.target.value,
                        }))
                      }
                      placeholder="Moisture Content"
                    />
                    <div className="space-y-1.5">
                      <label htmlFor="definition-category" className="field-label">
                        Property category
                      </label>
                      <select
                        id="definition-category"
                        className="field-input"
                        value={definitionForm.property_category}
                        onChange={(event) =>
                          setDefinitionForm((prev) => ({
                            ...prev,
                            property_category: event.target.value,
                          }))
                        }
                      >
                        <option value="chemical">Chemical</option>
                        <option value="physical">Physical</option>
                        <option value="functional">Functional</option>
                        <option value="operational">Operational</option>
                      </select>
                    </div>
                    <div className="space-y-1.5">
                      <label htmlFor="definition-data-type" className="field-label">
                        Data type
                      </label>
                      <select
                        id="definition-data-type"
                        className="field-input"
                        value={definitionForm.data_type}
                        onChange={(event) =>
                          setDefinitionForm((prev) => ({
                            ...prev,
                            data_type: event.target.value,
                          }))
                        }
                      >
                        <option value="NUMERIC">Numeric</option>
                        <option value="TEXT">Text</option>
                        <option value="BOOLEAN">Boolean</option>
                      </select>
                    </div>
                    <Input
                      label="Canonical unit (optional)"
                      value={definitionForm.canonical_unit}
                      onChange={(event) =>
                        setDefinitionForm((prev) => ({
                          ...prev,
                          canonical_unit: event.target.value,
                        }))
                      }
                      placeholder="percentage"
                    />
                    <Input
                      label="Measurement dimension"
                      value={definitionForm.measurement_dimension}
                      onChange={(event) =>
                        setDefinitionForm((prev) => ({
                          ...prev,
                          measurement_dimension: event.target.value,
                        }))
                      }
                      placeholder="ratio"
                    />
                  </div>
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={handleDefinitionSubmit}
                    isLoading={createDefinitionMutation.isPending}
                  >
                    Save property definition
                  </Button>
                </div>
              ) : null}

              <div className="grid gap-3 sm:grid-cols-2">
                <Input
                  label="Property name"
                  value={form.property_name}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      property_name: event.target.value,
                    }))
                  }
                  placeholder={selectedDefinition?.preferred_name || 'Density'}
                  hint="Defaults to the selected property definition."
                />
                <div className="space-y-1.5">
                  <label htmlFor="observation-basis" className="field-label">
                    Measurement basis
                  </label>
                  <select
                    id="observation-basis"
                    className="field-input"
                    value={form.measurement_basis}
                    onChange={(event) =>
                      setForm((prev) => ({
                        ...prev,
                        measurement_basis: event.target.value,
                      }))
                    }
                  >
                    <option value="dry">Dry</option>
                    <option value="wet">Wet</option>
                    <option value="as-received">As received</option>
                    <option value="other">Other</option>
                    <option value="">Not specified</option>
                  </select>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
                <Input
                  label="Raw value"
                  value={form.raw_value}
                  onChange={(event) =>
                    setForm((prev) => ({ ...prev, raw_value: event.target.value }))
                  }
                  placeholder="5.2 %"
                  required
                />
                <Input
                  label="Raw unit"
                  value={form.raw_unit}
                  onChange={(event) =>
                    setForm((prev) => ({ ...prev, raw_unit: event.target.value }))
                  }
                  placeholder="%"
                />
                <Input
                  label="Numeric value"
                  type="number"
                  step="any"
                  value={form.numeric_value}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      numeric_value: event.target.value,
                    }))
                  }
                  placeholder="5.2"
                />
                <Input
                  label="Normalised value"
                  type="number"
                  step="any"
                  value={form.normalised_value}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      normalised_value: event.target.value,
                    }))
                  }
                  placeholder="5.2"
                />
                <Input
                  label="Canonical unit"
                  value={form.canonical_unit}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      canonical_unit: event.target.value,
                    }))
                  }
                  placeholder={selectedDefinition?.canonical_unit || 'percentage'}
                />
                <Input
                  label="Text value (optional)"
                  value={form.text_value}
                  onChange={(event) =>
                    setForm((prev) => ({ ...prev, text_value: event.target.value }))
                  }
                />
                <div className="space-y-1.5">
                  <label htmlFor="observation-boolean" className="field-label">
                    Boolean value (optional)
                  </label>
                  <select
                    id="observation-boolean"
                    className="field-input"
                    value={form.boolean_value}
                    onChange={(event) =>
                      setForm((prev) => ({
                        ...prev,
                        boolean_value: event.target.value as '' | 'true' | 'false',
                      }))
                    }
                  >
                    <option value="">Not set</option>
                    <option value="true">True</option>
                    <option value="false">False</option>
                  </select>
                </div>
                <Input
                  label="Confidence score"
                  type="number"
                  step="0.01"
                  min="0"
                  max="1"
                  value={form.confidence_score}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      confidence_score: event.target.value,
                    }))
                  }
                  placeholder="0.95"
                />
              </div>

              <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
                <Input
                  label="Measurement method (optional)"
                  value={form.measurement_method}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      measurement_method: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Test standard (optional)"
                  value={form.test_standard}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      test_standard: event.target.value,
                    }))
                  }
                  placeholder="ASTM C188"
                />
                <Input
                  label="Sample identifier (optional)"
                  value={form.sample_identifier}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      sample_identifier: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Observed at (optional)"
                  type="datetime-local"
                  value={form.observed_at}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      observed_at: event.target.value,
                    }))
                  }
                />
                <Input
                  label="Facility reference (optional)"
                  value={form.facility_reference}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      facility_reference: event.target.value,
                    }))
                  }
                />
                <div className="space-y-1.5">
                  <label htmlFor="observation-status" className="field-label">
                    Initial status
                  </label>
                  <select
                    id="observation-status"
                    className="field-input"
                    value={form.observation_status}
                    onChange={(event) =>
                      setForm((prev) => ({
                        ...prev,
                        observation_status: event.target.value as ObservationStatus,
                      }))
                    }
                  >
                    <option value="UNVERIFIED">Unverified</option>
                    <option value="PENDING_REVIEW">Pending review</option>
                    <option value="VERIFIED">Verified</option>
                  </select>
                </div>
              </div>

              <div className="grid gap-3 sm:grid-cols-3">
                <Input
                  label="Source type (optional)"
                  value={form.source_type}
                  onChange={(event) =>
                    setForm((prev) => ({ ...prev, source_type: event.target.value }))
                  }
                  placeholder="LAB_MEASUREMENT"
                />
                <Input
                  label="Evidence record ID (optional)"
                  value={form.evidence_record_id}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      evidence_record_id: event.target.value,
                    }))
                  }
                  placeholder="UUID from ingestion evidence"
                />
                <Input
                  label="Extraction version ID (optional)"
                  value={form.extraction_version_id}
                  onChange={(event) =>
                    setForm((prev) => ({
                      ...prev,
                      extraction_version_id: event.target.value,
                    }))
                  }
                  placeholder="UUID from extraction version"
                />
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <Button
                  type="submit"
                  size="sm"
                  isLoading={createObservationMutation.isPending}
                >
                  <Check className="h-3.5 w-3.5" aria-hidden="true" />
                  Save observation
                </Button>
                <p className="text-[11px] text-circuit-faint">
                  Raw values are preserved; normalised values are stored separately.
                </p>
              </div>
            </form>
          </div>
        ) : null}

        <div className="space-y-2 p-3 sm:p-4">
          {observations.length === 0 ? (
            <div className="rounded-lg border border-dashed border-circuit-border-strong bg-circuit-void/25 px-4 py-10 text-center">
              <FlaskConical
                className="mx-auto h-6 w-6 text-circuit-faint"
                aria-hidden="true"
              />
              <p className="mt-2 text-sm font-medium text-circuit-text">
                No property observations yet
              </p>
              <p className="mt-1 text-xs text-circuit-muted">
                {canWrite
                  ? 'Add an observation to record raw, normalised and provenance details.'
                  : 'Observations will appear here once an analyst records them.'}
              </p>
            </div>
          ) : (
            observations.map((observation) => {
              const selected = observation.id === selectedObservationId;
              const provenance = provenanceStatus(observation);
              const normalisedDisplay =
                observation.normalised_value ?? observation.numeric_value;

              return (
                <div
                  key={observation.id}
                  className={cn(
                    'rounded-lg border transition-colors',
                    selected
                      ? 'border-circuit-emerald/45 bg-circuit-emerald/[0.045]'
                      : 'border-circuit-border bg-circuit-void/25 hover:border-circuit-border-strong',
                  )}
                >
                  <button
                    type="button"
                    aria-expanded={selected}
                    onClick={() => onSelectObservation(selected ? '' : observation.id)}
                    className="flex w-full items-start justify-between gap-3 px-3.5 py-3 text-left focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-emerald/40"
                  >
                    <div className="min-w-0">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="truncate text-sm font-medium text-circuit-text">
                          {observation.property_name}
                        </span>
                        <Badge variant={observationStatusTone(observation.observation_status)}>
                          {observationStatusLabel(observation.observation_status)}
                        </Badge>
                        {observation.is_superseded ? (
                          <Badge variant="neutral">Superseded</Badge>
                        ) : null}
                      </div>
                      <div className="mt-1.5 flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-circuit-muted">
                        <span>
                          Raw:{' '}
                          <span className="font-mono text-circuit-text">
                            {observation.raw_value}
                          </span>
                        </span>
                        <span>
                          Normalised:{' '}
                          <span className="font-mono text-circuit-lime">
                            {formatMeasurement(
                              normalisedDisplay,
                              observation.canonical_unit,
                            )}
                          </span>
                        </span>
                        <span className="font-mono text-[10px] uppercase tracking-[0.1em] text-circuit-faint">
                          {formatBasis(observation.measurement_basis)}
                        </span>
                      </div>
                      <div className="mt-1.5 flex flex-wrap gap-1.5">
                        <Badge variant={provenance.tone}>{provenance.label}</Badge>
                      </div>
                    </div>
                    {selected ? (
                      <ChevronUp className="mt-1 h-4 w-4 shrink-0 text-circuit-emerald" aria-hidden="true" />
                    ) : (
                      <ChevronDown className="mt-1 h-4 w-4 shrink-0 text-circuit-faint" aria-hidden="true" />
                    )}
                  </button>

                  {selected ? (
                    <div className="space-y-4 border-t border-circuit-border/70 px-3.5 py-4 sm:px-4">
                      <div className="grid gap-3 lg:grid-cols-2">
                        <div className="rounded-lg border border-circuit-border bg-circuit-void/35 p-3.5">
                          <div className="flex items-center gap-2">
                            <Gauge className="h-4 w-4 text-circuit-lime" aria-hidden="true" />
                            <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
                              Scientific values
                            </h4>
                          </div>
                          <dl className="mt-3 space-y-0">
                            <DetailRow label="Raw value">{observation.raw_value}</DetailRow>
                            <DetailRow label="Raw unit">
                              {observation.raw_unit || '—'}
                            </DetailRow>
                            <DetailRow label="Numeric value">
                              {observation.numeric_value !== null
                                ? formatNumber(observation.numeric_value)
                                : '—'}
                            </DetailRow>
                            <DetailRow label="Normalised value">
                              {normalisedDisplay !== null
                                ? formatMeasurement(
                                    normalisedDisplay,
                                    observation.canonical_unit,
                                  )
                                : '—'}
                            </DetailRow>
                            <DetailRow label="Canonical unit">
                              {observation.canonical_unit || '—'}
                            </DetailRow>
                            <DetailRow label="Text value">
                              {observation.text_value || '—'}
                            </DetailRow>
                            <DetailRow label="Boolean value">
                              {observation.boolean_value === null ||
                              observation.boolean_value === undefined
                                ? '—'
                                : observation.boolean_value
                                  ? 'True'
                                  : 'False'}
                            </DetailRow>
                            <DetailRow label="Measurement basis">
                              {formatBasis(observation.measurement_basis)}
                            </DetailRow>
                            <DetailRow label="Measurement method">
                              {observation.measurement_method || '—'}
                            </DetailRow>
                            <DetailRow label="Test standard">
                              {observation.test_standard || '—'}
                            </DetailRow>
                            <DetailRow label="Confidence score">
                              {observation.confidence_score !== null
                                ? formatNumber(observation.confidence_score, 3)
                                : '—'}
                            </DetailRow>
                          </dl>
                        </div>

                        <div className="space-y-3">
                          <MeasurementConditionPanel
                            observation={observation}
                            onDataChanged={onDataChanged}
                          />

                          <div className="rounded-lg border border-circuit-border bg-circuit-void/25 p-3.5">
                            <div className="flex items-center gap-2">
                              <Link2 className="h-4 w-4 text-circuit-cyan" aria-hidden="true" />
                              <h4 className="text-xs font-semibold uppercase tracking-[0.12em] text-circuit-muted">
                                Evidence & provenance
                              </h4>
                            </div>
                            <dl className="mt-3 space-y-0">
                              <DetailRow label="Observation status">
                                <Badge
                                  variant={observationStatusTone(
                                    observation.observation_status,
                                  )}
                                >
                                  {observationStatusLabel(
                                    observation.observation_status,
                                  )}
                                </Badge>
                              </DetailRow>
                              <DetailRow label="Source type">
                                {observation.source_type || '—'}
                              </DetailRow>
                              <DetailRow label="Source reliability">
                                {observation.source_reliability_classification ||
                                  'UNKNOWN'}
                              </DetailRow>
                              <DetailRow label="Validation outcome">
                                <Badge
                                  variant={
                                    observation.validation_outcome === 'VALID'
                                      ? 'emerald'
                                      : observation.validation_outcome === 'INVALID'
                                        ? 'danger'
                                        : observation.validation_outcome ===
                                            'VALID_WITH_WARNINGS'
                                          ? 'amber'
                                          : observation.validation_outcome ===
                                              'REQUIRES_REVIEW'
                                            ? 'amber'
                                            : 'neutral'
                                  }
                                >
                                  {(observation.validation_outcome || 'NOT VALIDATED').replace(
                                    /_/g,
                                    ' ',
                                  )}
                                </Badge>
                              </DetailRow>
                              <DetailRow label="Evidence record">
                                {observation.evidence_record_id || 'Not linked'}
                              </DetailRow>
                              <DetailRow label="Extraction version">
                                {observation.extraction_version_id || 'Not linked'}
                              </DetailRow>
                              <DetailRow label="Sample identifier">
                                {observation.sample_identifier || '—'}
                              </DetailRow>
                              <DetailRow label="Sample date">
                                {formatDateTime(observation.sample_date)}
                              </DetailRow>
                              <DetailRow label="Measurement date">
                                {formatDateTime(observation.measurement_date)}
                              </DetailRow>
                              <DetailRow label="Observed at">
                                {formatDateTime(observation.observed_at)}
                              </DetailRow>
                              <DetailRow label="Facility reference">
                                {observation.facility_reference || '—'}
                              </DetailRow>
                              <DetailRow label="Observation ID">
                                {observation.id}
                              </DetailRow>
                              <DetailRow label="Property definition">
                                {observation.property_definition_id}
                              </DetailRow>
                              <DetailRow label="Created">
                                {formatDateTime(observation.created_at)}
                              </DetailRow>
                              <DetailRow label="Updated">
                                {formatDateTime(observation.updated_at)}
                              </DetailRow>
                              {observation.is_superseded ? (
                                <DetailRow label="Superseded by version">
                                  {observation.superseded_by_version_id || 'Recorded'}
                                </DetailRow>
                              ) : null}
                            </dl>
                            {observation.validation_messages &&
                            observation.validation_messages.length > 0 ? (
                              <ul className="mt-3 space-y-1 rounded-md border border-circuit-amber/30 bg-circuit-amber/[0.06] px-2.5 py-2 text-[11px] leading-relaxed text-amber-100">
                                {observation.validation_messages.map((message) => (
                                  <li key={message}>• {message}</li>
                                ))}
                              </ul>
                            ) : null}
                            {!observation.evidence_record_id &&
                            !observation.extraction_version_id &&
                            !observation.source_type ? (
                              <p className="mt-3 rounded-md border border-circuit-amber/30 bg-circuit-amber/[0.06] px-2.5 py-2 text-[11px] leading-relaxed text-amber-100">
                                This observation has no linked provenance yet. Link an evidence record or extraction version when re-recording to preserve traceability.
                              </p>
                            ) : null}
                          </div>
                        </div>
                      </div>

                      <div className="flex flex-wrap gap-2">
                        <span className="inline-flex items-center gap-1.5 text-[11px] text-circuit-faint">
                          <ListTree className="h-3.5 w-3.5" aria-hidden="true" />
                          Audit version history is available in the Review Workflow tab.
                        </span>
                        <span className="inline-flex items-center gap-1.5 text-[11px] text-circuit-faint">
                          <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                          Created {formatDateTime(observation.created_at)}
                        </span>
                      </div>
                    </div>
                  ) : null}
                </div>
              );
            })
          )}
        </div>
      </Card>
    </div>
  );
}
