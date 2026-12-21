import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { LoginPage } from '@/features/auth/LoginPage';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';
import { TEST_SESSION } from '@/test/fixtures';
import { renderWithProviders } from '@/test/render';
import { ApiRequestError } from '@/utils/apiError';

vi.mock('@/services/auth.service', () => ({
  authService: {
    login: vi.fn(),
    register: vi.fn(),
    refreshSession: vi.fn(),
    logout: vi.fn(),
    me: vi.fn(),
  },
}));

describe('LoginPage', () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, accessToken: null, status: 'unauthenticated' });
    vi.mocked(authService.login).mockReset();
  });

  it('renders the login form and registration link', () => {
    renderWithProviders(<LoginPage />, { route: '/login' });

    expect(screen.getByRole('heading', { name: 'Welcome back' })).toBeInTheDocument();
    expect(screen.getByLabelText('Email address')).toBeInTheDocument();
    expect(screen.getByLabelText('Password')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument();
    expect(screen.getByRole('link', { name: 'Create an organisation account' })).toHaveAttribute(
      'href',
      '/register',
    );
  });

  it('shows validation errors for invalid submissions without calling the API', async () => {
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />, { route: '/login' });

    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Email is required.')).toBeInTheDocument();
    expect(await screen.findByText('Password is required.')).toBeInTheDocument();
    expect(authService.login).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText('Email address'), 'not-an-email');
    await user.type(screen.getByLabelText('Password'), 'some-password');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Enter a valid email address.')).toBeInTheDocument();
    expect(authService.login).not.toHaveBeenCalled();
  });

  it('calls the API with valid credentials and stores the session', async () => {
    const user = userEvent.setup();
    vi.mocked(authService.login).mockResolvedValue(TEST_SESSION);
    renderWithProviders(<LoginPage />, { route: '/login' });

    await user.type(screen.getByLabelText('Email address'), 'ada@example.com');
    await user.type(screen.getByLabelText('Password'), 'CircuitTest!2026');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    await waitFor(() => {
      expect(authService.login).toHaveBeenCalledTimes(1);
    });
    // TanStack Query passes its mutation context as a second argument.
    expect(vi.mocked(authService.login).mock.calls[0]?.[0]).toEqual({
      email: 'ada@example.com',
      password: 'CircuitTest!2026',
    });
    await waitFor(() => {
      const state = useAuthStore.getState();
      expect(state.status).toBe('authenticated');
      expect(state.accessToken).toBe(TEST_SESSION.access_token);
      expect(state.user?.email).toBe('ada@example.com');
    });
  });

  it('displays an understandable message when the API rejects credentials', async () => {
    const user = userEvent.setup();
    vi.mocked(authService.login).mockRejectedValue(
      new ApiRequestError('Invalid email or password.', {
        status: 401,
        code: 'invalid_credentials',
      }),
    );
    renderWithProviders(<LoginPage />, { route: '/login' });

    await user.type(screen.getByLabelText('Email address'), 'ada@example.com');
    await user.type(screen.getByLabelText('Password'), 'WrongPassword!2026');
    await user.click(screen.getByRole('button', { name: 'Sign in' }));

    expect(await screen.findByText('Sign-in failed')).toBeInTheDocument();
    expect(screen.getAllByText('Invalid email or password.').length).toBeGreaterThan(0);
    expect(screen.queryByText(/Something went wrong/i)).not.toBeInTheDocument();
    expect(useAuthStore.getState().status).toBe('unauthenticated');
  });

  it('shows the success notice after registration', () => {
    renderWithProviders(<LoginPage />, { route: '/login?registered=1' });

    expect(screen.getByText('Account created')).toBeInTheDocument();
    expect(
      screen.getByText(/Your organisation workspace is ready\. Sign in with your new credentials\./),
    ).toBeInTheDocument();
  });
});
