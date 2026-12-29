import { render, screen, waitFor, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '@/app/App';
import { AppRoutes } from '@/app/router';
import { authService } from '@/services/auth.service';
import { auditService } from '@/services/audit.service';
import { healthService } from '@/services/health.service';
import { organisationService } from '@/services/organisation.service';
import { ingestionService } from '@/services/ingestion.service';
import { knowledgeGraphService } from '@/features/knowledge-graph/api.service';
import { materialIntelligenceService } from '@/features/material-intelligence/api.service';
import { applicationSuitabilityService } from '@/features/application-suitability/api.service';
import { standardsService } from '@/features/standards/api.service';
import { reportsService } from '@/features/reports/api.service';
import { useAuthStore } from '@/stores/authStore';
import { useUiStore } from '@/stores/uiStore';
import { TEST_ORGANISATION, TEST_SESSION, TEST_USER } from '@/test/fixtures';
import { renderWithProviders } from '@/test/render';

vi.mock('@/services/auth.service', () => ({
  authService: {
    login: vi.fn(),
    register: vi.fn(),
    refreshSession: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
  },
}));

vi.mock('@/services/health.service', () => ({
  healthService: {
    getHealth: vi.fn(),
    getReadiness: vi.fn(),
  },
}));

vi.mock('@/services/audit.service', () => ({
  auditService: {
    listRecent: vi.fn(),
  },
}));

vi.mock('@/services/organisation.service', () => ({
  organisationService: {
    getMyOrganisation: vi.fn(),
    updateMyOrganisation: vi.fn(),
  },
}));

vi.mock('@/services/ingestion.service', () => ({
  ingestionService: {
    listDocuments: vi.fn(),
    listJobs: vi.fn(),
  },
}));

vi.mock('@/features/knowledge-graph/api.service', () => ({
  knowledgeGraphService: {
    listFacilities: vi.fn(),
  },
}));

vi.mock('@/features/material-intelligence/api.service', () => ({
  materialIntelligenceService: {
    listProfiles: vi.fn(),
    pendingReviewCount: vi.fn(),
  },
}));

vi.mock('@/features/application-suitability/api.service', () => ({
  applicationSuitabilityService: {
    listSuitabilityAssessments: vi.fn(),
  },
}));

vi.mock('@/features/standards/api.service', () => ({
  standardsService: {
    listStandards: vi.fn(),
  },
}));

vi.mock('@/features/reports/api.service', () => ({
  reportsService: {
    listReports: vi.fn(),
  },
}));

function authenticate() {
  useAuthStore.setState({
    user: TEST_USER,
    accessToken: TEST_SESSION.access_token,
    status: 'authenticated',
  });
}

describe('CIRCUIT application', () => {
  beforeEach(() => {
    window.history.pushState({}, '', '/');
    useUiStore.setState({ sidebarOpen: false });
    authenticate();

    vi.mocked(healthService.getHealth).mockResolvedValue({
      status: 'ok',
      service: 'CIRCUIT',
      version: '0.1.0',
      environment: 'test',
      timestamp: '2026-12-21T10:00:00Z',
    });
    vi.mocked(healthService.getReadiness).mockResolvedValue({
      status: 'ok',
      service: 'CIRCUIT',
      version: '0.1.0',
      checks: { database: 'ok', postgis: 'enabled', postgis_version: '3.7.0' },
      timestamp: '2026-12-21T10:00:00Z',
    });
    vi.mocked(organisationService.getMyOrganisation).mockResolvedValue(TEST_ORGANISATION);
    vi.mocked(auditService.listRecent).mockResolvedValue([
      {
        id: '33333333-3333-4333-8333-333333333333',
        organisation_id: TEST_USER.organisation_id,
        actor_user_id: TEST_USER.id,
        action: 'auth.login',
        entity_type: 'user',
        entity_id: TEST_USER.id,
        metadata: {},
        created_at: '2026-12-21T09:00:00Z',
      },
    ]);
    vi.mocked(authService.logout).mockResolvedValue(undefined);
    vi.mocked(ingestionService.listDocuments).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 0,
    });
    vi.mocked(ingestionService.listJobs).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 5,
      total_pages: 0,
    });
    vi.mocked(knowledgeGraphService.listFacilities).mockResolvedValue([]);
    vi.mocked(materialIntelligenceService.listProfiles).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 0,
    });
    vi.mocked(materialIntelligenceService.pendingReviewCount).mockResolvedValue({
      pending_review_count: 0,
    });
    vi.mocked(applicationSuitabilityService.listSuitabilityAssessments).mockResolvedValue(
      [],
    );
    vi.mocked(standardsService.listStandards).mockResolvedValue([]);
    vi.mocked(reportsService.listReports).mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 50,
      total_pages: 0,
    });
  });

  it('renders the application shell and an honest overview', async () => {
    render(<App />);

    expect(
      await screen.findByRole('heading', { name: /Make industrial resources work smarter/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/INDUSTRIAL RESOURCE INTELLIGENCE/i),
    ).toBeInTheDocument();

    expect(screen.queryAllByText('No data yet')).toHaveLength(0);
    // Primary navigation sections render in the application shell.
    expect(screen.queryAllByText('Materials').length).toBeGreaterThan(0);
    expect(screen.queryAllByText('Compliance').length).toBeGreaterThan(0);
    expect(screen.getByText('Material profiles')).toBeInTheDocument();
    expect(screen.queryAllByText('Assessments').length).toBeGreaterThan(0);
    expect(screen.getByText('Published standards')).toBeInTheDocument();
    expect(screen.queryAllByText('Reports').length).toBeGreaterThan(0);
    expect(screen.getAllByText('0')).toHaveLength(7);
    expect(await screen.findByText('Signed in')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /Open account menu for Ada Lovelace/i })).toBeInTheDocument();
  });

  it('redirects unauthenticated users away from protected routes', async () => {
    useAuthStore.setState({ user: null, accessToken: null, status: 'unauthenticated' });

    renderWithProviders(<AppRoutes />, { route: '/settings' });

    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
    expect(screen.queryByText('Account and organisation')).not.toBeInTheDocument();
    expect(screen.queryByRole('heading', { level: 1, name: 'Settings' })).not.toBeInTheDocument();
  });

  it('shows a loading state while the session is being checked', () => {
    useAuthStore.setState({ user: null, accessToken: null, status: 'loading' });

    renderWithProviders(<AppRoutes />, { route: '/' });

    expect(screen.getByText('Checking your session…')).toBeInTheDocument();
    expect(
      screen.queryByRole('heading', { name: /Make industrial resources work smarter/i }),
    ).not.toBeInTheDocument();
  });

  it('navigates between modules from the top navigation', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppRoutes />, { route: '/' });

    expect(
      await screen.findByRole('heading', { name: /Make industrial resources work smarter/i }),
    ).toBeInTheDocument();
    const topNav = screen.getByRole('navigation', { name: 'Primary navigation' });
    const materialsLink = within(topNav).getByRole('link', { name: 'Materials' });
    await user.click(materialsLink);

    await waitFor(() => {
      expect(
        screen.getAllByRole('heading', { name: /Know your materials/i }),
      ).toHaveLength(1);
    });
    expect(
      await screen.findByRole('button', { name: /Upload Your First Document/i }),
    ).toBeInTheDocument();
    expect(
      within(topNav).getByRole('link', { name: 'Materials' }),
    ).toHaveAttribute('aria-current', 'page');
  });

  it('clears authentication state on logout and returns to login', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppRoutes />, { route: '/' });

    await screen.findByRole('heading', { name: /Make industrial resources work smarter/i });
    await user.click(screen.getByRole('button', { name: /Open account menu for Ada Lovelace/i }));
    await user.click(await screen.findByRole('menuitem', { name: /Sign out/i }));

    await waitFor(() => {
      expect(authService.logout).toHaveBeenCalledTimes(1);
    });
    await waitFor(() => {
      const state = useAuthStore.getState();
      expect(state.status).toBe('unauthenticated');
      expect(state.user).toBeNull();
      expect(state.accessToken).toBeNull();
    });
    expect(await screen.findByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
  });
});
