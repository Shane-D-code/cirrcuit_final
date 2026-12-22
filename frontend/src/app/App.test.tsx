import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import App from '@/app/App';
import { AppRoutes } from '@/app/router';
import { authService } from '@/services/auth.service';
import { auditService } from '@/services/audit.service';
import { healthService } from '@/services/health.service';
import { organisationService } from '@/services/organisation.service';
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
  });

  it('renders the application shell and an honest overview', async () => {
    render(<App />);

    expect(await screen.findByRole('heading', { level: 1, name: 'Overview' })).toBeInTheDocument();
    expect(
      await screen.findByRole('heading', { name: /Welcome back, Ada/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/You are working in Northwind Circular as administrator\./),
    ).toBeInTheDocument();

    expect(screen.getAllByText('No data yet')).toHaveLength(4);
    expect(screen.getByText('Total resources')).toBeInTheDocument();
    expect(screen.getByText('Registered facilities')).toBeInTheDocument();
    expect(screen.getByText('Potential matches')).toBeInTheDocument();
    expect(screen.getByText('Resource recovery')).toBeInTheDocument();
    expect(
      screen.getByText(/No scientific analysis, matching or simulation has occurred yet\./),
    ).toBeInTheDocument();

    expect(await screen.findByText('All checks passing')).toBeInTheDocument();
    expect(screen.getByText('PostGIS 3.7.0')).toBeInTheDocument();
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
    expect(screen.queryByRole('heading', { level: 1, name: 'Overview' })).not.toBeInTheDocument();
  });

  it('navigates between modules from the sidebar', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppRoutes />, { route: '/' });

    expect(await screen.findByRole('heading', { level: 1, name: 'Overview' })).toBeInTheDocument();
    const resourceLink = screen.getByRole('link', { name: 'Resource Discovery' });
    await user.click(resourceLink);

    await waitFor(() => {
      expect(
        screen.getAllByRole('heading', { level: 1, name: 'Resource Discovery' }),
      ).toHaveLength(2);
    });
    expect(
      screen.getByRole('button', { name: /Choose files/i }),
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/No documents yet/i),
    ).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Resource Discovery' })).toHaveAttribute(
      'aria-current',
      'page',
    );
  });

  it('clears authentication state on logout and returns to login', async () => {
    const user = userEvent.setup();
    renderWithProviders(<AppRoutes />, { route: '/' });

    await screen.findByRole('heading', { level: 1, name: 'Overview' });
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
