import { screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { MaterialIntelligencePage } from '@/features/material-intelligence/MaterialIntelligencePage';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { useAuthStore } from '@/stores/authStore';
import { TEST_USER } from '@/test/fixtures';
import { renderWithProviders } from '@/test/render';
import type {
  MaterialProfileRead,
  MaterialPropertyObservationRead,
  ObservationVersionRead,
  ProfileCompleteness,
  ProfileStatistics,
  PropertyDefinition,
} from '@/types/material-intelligence';

vi.mock('@/features/material-intelligence/api.service', () => ({
  materialIntelligenceService: {
    listProfiles: vi.fn(),
    getProfile: vi.fn(),
    createProfile: vi.fn(),
    updateProfile: vi.fn(),
    listObservations: vi.fn(),
    createObservation: vi.fn(),
    getObservation: vi.fn(),
    reviewObservation: vi.fn(),
    supersedeObservation: vi.fn(),
    getObservationVersions: vi.fn(),
    compareObservations: vi.fn(),
    getStatistics: vi.fn(),
    getCompleteness: vi.fn(),
    listMaterialConcepts: vi.fn(),
    createMaterialConcept: vi.fn(),
    listPropertyDefinitions: vi.fn(),
    createPropertyDefinition: vi.fn(),
    createMeasurementCondition: vi.fn(),
  },
}));

const PROFILE_ID = 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa';
const OBSERVATION_ID = 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb';
const DENSITY_OBSERVATION_ID = 'cccccccc-cccc-4ccc-8ccc-cccccccccccc';
const EVIDENCE_ID = 'dddddddd-dddd-4ddd-8ddd-dddddddddddd';
const EXTRACTION_ID = 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee';
const ORGANISATION_ID = TEST_USER.organisation_id;

const profile: MaterialProfileRead = {
  id: PROFILE_ID,
  material_concept_id: 'ffffffff-ffff-4fff-8fff-ffffffffffff',
  profile_type: 'ORGANISATION',
  profile_name: 'Fly Ash — Portland Cement',
  profile_status: 'ACTIVE',
  organisation_id: ORGANISATION_ID,
  description: 'Pozzolanic fly ash profile.',
  geographic_scope: 'North America',
  industrial_sector: 'Construction',
  facility_reference: 'Portland Plant #3',
  source_classification: 'PRIMARY_LAB_REPORT',
  observation_count: 2,
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-21T10:00:00Z',
};

const moistureObservation: MaterialPropertyObservationRead = {
  id: OBSERVATION_ID,
  material_profile_id: PROFILE_ID,
  material_concept_id: profile.material_concept_id,
  property_definition_id: '11111111-1111-4111-8111-111111111111',
  property_name: 'Moisture Content',
  canonical_property: null,
  raw_value: '4.8',
  numeric_value: 4.8,
  text_value: null,
  boolean_value: null,
  raw_unit: '%',
  canonical_unit: '%',
  normalised_value: 4.8,
  measurement_basis: 'dry',
  measurement_method: 'Oven drying',
  test_standard: 'ASTM D2216',
  sample_identifier: 'FA-001',
  sample_date: null,
  measurement_date: null,
  observed_at: '2026-12-20T10:30:00Z',
  source_type: 'LAB_MEASUREMENT',
  evidence_record_id: EVIDENCE_ID,
  extraction_version_id: EXTRACTION_ID,
  organisation_id: ORGANISATION_ID,
  facility_reference: 'Plant #3',
  observation_status: 'UNVERIFIED',
  confidence_score: 0.96,
  measurement_condition_id: '22222222-2222-4222-8222-222222222222',
  measurement_condition: {
    id: '22222222-2222-4222-8222-222222222222',
    temperature_celsius: 105,
    pressure_pa: 101325,
    moisture_basis: 'dry',
    dry_wet_basis: 'dry',
    sample_preparation: 'Oven dried at 105 °C for 24 h',
    particle_size_fraction: null,
    test_method: 'Oven drying',
    testing_standard: 'ASTM D2216',
    instrument_or_laboratory: 'Analytical Lab A',
    measurement_duration_minutes: 1440,
    environmental_conditions: 'Laboratory ambient 22 °C, 45% RH',
    created_at: '2026-12-20T10:31:00Z',
    updated_at: '2026-12-20T10:31:00Z',
  },
  is_superseded: false,
  superseded_by_version_id: null,
  created_at: '2026-12-20T10:31:00Z',
  updated_at: '2026-12-20T10:31:00Z',
};

const densityObservation: MaterialPropertyObservationRead = {
  ...moistureObservation,
  id: DENSITY_OBSERVATION_ID,
  property_definition_id: '33333333-3333-4333-8333-333333333333',
  property_name: 'Density',
  raw_value: '2.45',
  numeric_value: 2.45,
  raw_unit: 'g/cm3',
  canonical_unit: 'g/cm3',
  normalised_value: 2.45,
  measurement_basis: 'as-received',
  measurement_method: 'Pycnometry',
  test_standard: 'ASTM C188',
  sample_identifier: 'FA-003',
  observation_status: 'VERIFIED',
  confidence_score: 0.99,
  measurement_condition_id: null,
  measurement_condition: null,
};

const densityDefinition: PropertyDefinition = {
  id: densityObservation.property_definition_id,
  property_code: 'DENSITY',
  preferred_name: 'Density',
  description: null,
  property_category: 'physical',
  data_type: 'NUMERIC',
  canonical_unit: 'g/cm3',
  measurement_dimension: 'density',
  measurement_method: null,
  is_quantitative: true,
  is_condition_dependent: false,
  is_identity_defining: false,
  applicable_material_types: [],
  valid_measurement_units: null,
  min_value: null,
  max_value: null,
  ontology_version: '1.0',
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-20T10:00:00Z',
};

const statistics: ProfileStatistics = {
  property: 'Moisture Content',
  properties: ['Density', 'Moisture Content'],
  unit: '%',
  units: ['%', 'g/cm3'],
  measurement_basis: null,
  count: 2,
  observation_count: 2,
  excluded_count: 1,
  min: 2.45,
  max: 5.4,
  mean: 3.925,
  median: 3.925,
  std_dev: 2.086,
  q1: 3.1875,
  q3: 4.6625,
  iqr: 1.475,
  percentiles: { '10': 2.745, '25': 3.1875, '50': 3.925, '75': 4.6625, '90': 5.07 },
  sample_exclusion_reason: 'superseded_observation',
  exclusion_reasons: ['superseded_observation'],
  applicable_filters: {
    organisation: null,
    measurement_basis: null,
    status: 'VERIFIED',
    start_date: null,
    end_date: null,
    facility_reference: null,
  },
  time_window: { start: null, end: null },
  statistical_method: 'descriptive_statistics_sample',
};

const completeness: ProfileCompleteness = {
  completeness_score: 80,
  max_score: 100,
  profile_type: 'ORGANISATION',
  total_observations: 2,
  verified_observations: 1,
  verification_rate: 50,
  observations_with_measurement_conditions: 1,
  observations_with_evidence_linkage: 2,
  observations_with_extraction_version: 2,
  observations_with_provenance: 2,
  completeness_factors: {},
  dimensions: {
    chemical_composition: false,
    physical_properties: true,
    functional_properties: false,
    operational_characteristics: true,
    measurement_methods: true,
    provenance: true,
    measurement_conditions: true,
  },
};

const version: ObservationVersionRead = {
  id: '44444444-4444-4444-8444-444444444444',
  observation_id: OBSERVATION_ID,
  version_number: 1,
  raw_value: '4.8',
  numeric_value: 4.8,
  raw_unit: '%',
  canonical_unit: '%',
  measurement_basis: 'dry',
  measurement_method: 'Oven drying',
  test_standard: 'ASTM D2216',
  sample_identifier: 'FA-001',
  sample_date: null,
  measurement_date: null,
  observed_at: '2026-12-20T10:30:00Z',
  source_type: 'LAB_MEASUREMENT',
  evidence_id: EVIDENCE_ID,
  extraction_version_id: EXTRACTION_ID,
  organisation_id: ORGANISATION_ID,
  facility_reference: 'Plant #3',
  review_status: 'VERIFIED',
  confidence_score: 0.96,
  correction_reason: 'Post-calibration oven correction',
  corrected_by_user_id: TEST_USER.id,
  created_at: '2026-12-21T12:00:00Z',
};

function mockBaseData() {
  vi.mocked(materialIntelligenceService.listProfiles).mockResolvedValue({
    items: [profile],
    total: 1,
    page: 1,
    page_size: 20,
    total_pages: 1,
  });
  vi.mocked(materialIntelligenceService.listMaterialConcepts).mockResolvedValue([]);
  vi.mocked(materialIntelligenceService.getProfile).mockResolvedValue(profile);
  vi.mocked(materialIntelligenceService.listObservations).mockResolvedValue([
    moistureObservation,
    densityObservation,
  ]);
  vi.mocked(materialIntelligenceService.listPropertyDefinitions).mockResolvedValue([
    densityDefinition,
  ]);
}

async function openProfile(user: ReturnType<typeof userEvent.setup>) {
  renderWithProviders(<MaterialIntelligencePage />, { route: '/material-intelligence' });
  const profileButton = await screen.findByRole('button', {
    name: /Fly Ash — Portland Cement/,
  });
  await user.click(profileButton);
  await screen.findAllByRole('heading', { name: 'Fly Ash — Portland Cement' });
}

describe('MaterialIntelligencePage', () => {
  beforeEach(() => {
    vi.resetAllMocks();
    useAuthStore.setState({
      user: TEST_USER,
      accessToken: 'test-token',
      status: 'authenticated',
    });
    mockBaseData();
  });

  it('explores a profile and shows raw/normalised values, conditions and provenance', async () => {
    const user = userEvent.setup();
    await openProfile(user);

    expect(await screen.findByText('Scientific property viewer')).toBeInTheDocument();
    expect(screen.getAllByText('Raw + normalised values').length).toBeGreaterThan(0);

    const observationButton = await screen.findByRole('button', {
      name: /Moisture Content/,
    });
    expect(screen.getAllByText('Evidence + extraction linked').length).toBeGreaterThan(0);
    await user.click(observationButton);

    expect(await screen.findByText('Scientific values')).toBeInTheDocument();
    expect(screen.getAllByText('4.8 %').length).toBeGreaterThan(0);
    expect(screen.getByText('Laboratory ambient 22 °C, 45% RH')).toBeInTheDocument();
    expect(screen.getByText(EVIDENCE_ID)).toBeInTheDocument();
    expect(screen.getByText(EXTRACTION_ID)).toBeInTheDocument();
    expect(screen.getByText('Oven dried at 105 °C for 24 h')).toBeInTheDocument();
  });

  it('advances a review and supersedes an observation with version history', async () => {
    const user = userEvent.setup();
    vi.mocked(materialIntelligenceService.reviewObservation).mockResolvedValue({
      ...moistureObservation,
      observation_status: 'PENDING_REVIEW',
    });
    vi.mocked(materialIntelligenceService.supersedeObservation).mockResolvedValue({
      ...moistureObservation,
      observation_status: 'VERIFIED',
      is_superseded: true,
      superseded_by_version_id: version.id,
    });
    vi.mocked(materialIntelligenceService.getObservationVersions).mockResolvedValue([
      version,
    ]);

    await openProfile(user);
    await user.click(screen.getByRole('tab', { name: 'Review Workflow' }));

    await screen.findByRole('heading', {
      name: 'Observation Review Workflow',
    });
    const observationReference = await screen.findByText(
      new RegExp(`Obs ${OBSERVATION_ID}`),
    );
    const card = observationReference.closest('div.rounded-lg') as HTMLElement;
    expect(card).not.toBeNull();
    await user.click(within(card).getByRole('button', { name: 'Submit for review' }));
    await waitFor(() => {
      expect(materialIntelligenceService.reviewObservation).toHaveBeenCalledWith(
        OBSERVATION_ID,
        undefined,
      );
    });

    await user.click(
      within(card).getByRole('button', { name: /Supersede \/ correct/ }),
    );
    await user.type(
      within(card).getByLabelText('Correction reason'),
      'Post-calibration oven correction',
    );
    await user.click(
      within(card).getByRole('button', { name: 'Confirm supersession' }),
    );

    await waitFor(() => {
      expect(materialIntelligenceService.supersedeObservation).toHaveBeenCalledWith(
        OBSERVATION_ID,
        {
          correction_reason: 'Post-calibration oven correction',
          new_observation_data: undefined,
        },
      );
    });
    expect(
      await screen.findByText(/Observation superseded\. Original values and review status/),
    ).toBeInTheDocument();
    expect(await screen.findByText('Immutable observation versions')).toBeInTheDocument();
    expect(await screen.findByText('v1')).toBeInTheDocument();
    expect(
      within(card).getAllByText('Post-calibration oven correction').length,
    ).toBeGreaterThan(0);
  });

  it('renders variability, completeness, exclusions and comparability results', async () => {
    const user = userEvent.setup();
    vi.mocked(materialIntelligenceService.getStatistics).mockResolvedValue(statistics);
    vi.mocked(materialIntelligenceService.getCompleteness).mockResolvedValue(completeness);
    vi.mocked(materialIntelligenceService.compareObservations).mockResolvedValue({
      observation_id_a: OBSERVATION_ID,
      observation_id_b: DENSITY_OBSERVATION_ID,
      result: 'COMPARABLE_AFTER_CONVERSION',
      reason: "Property 'Density' comparable after unit conversion: 'g/cm3' -> 'kg/m3'",
      property_a: 'Density',
      property_b: 'Density',
      unit_a: 'g/cm3',
      unit_b: 'kg/m3',
      dimension_compat: 'CONVERTIBLE',
      conversion_factor: 1000,
      conditions_match: true,
      notes: ['Conversion factor 1000.0'],
    });

    await openProfile(user);
    await user.click(screen.getByRole('tab', { name: 'Variability & Completeness' }));

    expect(await screen.findByRole('heading', { name: 'Variability Analysis' })).toBeInTheDocument();
    expect(await screen.findByText('Multiple properties or units included')).toBeInTheDocument();
    expect((await screen.findAllByText(/superseded observation/i)).length).toBeGreaterThan(0);
    expect(await screen.findByText('Completeness Assessment')).toBeInTheDocument();
    expect(screen.getByText('80')).toBeInTheDocument();
    expect(screen.getByText('Physical properties')).toBeInTheDocument();

    await user.click(screen.getByRole('tab', { name: 'Comparability' }));
    expect(await screen.findByRole('heading', { name: 'Comparability View' })).toBeInTheDocument();

    await user.click(
      screen.getByRole('button', { name: 'Run comparability assessment' }),
    );
    expect(await screen.findByText('Comparable after conversion')).toBeInTheDocument();
    expect(
      screen.getByText("Property 'Density' comparable after unit conversion: 'g/cm3' -> 'kg/m3'"),
    ).toBeInTheDocument();
    expect(screen.getByText('1000')).toBeInTheDocument();
    expect(vi.mocked(materialIntelligenceService.compareObservations)).toHaveBeenCalledWith(
      expect.objectContaining({
        obs_a_id: OBSERVATION_ID,
        obs_b_id: DENSITY_OBSERVATION_ID,
        allow_unit_conversion: true,
        require_same_basis: true,
        allow_different_conditions: false,
      }),
    );
  });
});
