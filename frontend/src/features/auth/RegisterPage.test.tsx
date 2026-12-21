import { screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { useLocation } from 'react-router-dom';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { RegisterPage } from '@/features/auth/RegisterPage';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';
import { TEST_USER } from '@/test/fixtures';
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

function LocationProbe() {
  const location = useLocation();
  return <div data-testid="location">{`${location.pathname}${location.search}`}</div>;
}

async function fillValidRegistration(user: ReturnType<typeof userEvent.setup>) {
  await user.type(screen.getByLabelText('Full name'), 'Ada Lovelace');
  await user.type(screen.getByLabelText('Organisation name'), 'Northwind Circular');
  await user.type(screen.getByLabelText('Work email'), 'ada@example.com');
  await user.type(screen.getByLabelText('Password'), 'CircuitTest!2026');
  await user.type(screen.getByLabelText('Confirm password'), 'CircuitTest!2026');
}

describe('RegisterPage', () => {
  beforeEach(() => {
    useAuthStore.setState({ user: null, accessToken: null, status: 'unauthenticated' });
    vi.mocked(authService.register).mockReset();
  });

  it('renders the registration form', () => {
    renderWithProviders(<RegisterPage />, { route: '/register' });

    expect(screen.getByRole('heading', { name: 'Create your workspace' })).toBeInTheDocument();
    for (const label of [
      'Full name',
      'Organisation name',
      'Work email',
      'Password',
      'Confirm password',
    ]) {
      expect(screen.getByLabelText(label)).toBeInTheDocument();
    }
    expect(screen.getByRole('link', { name: 'Sign in' })).toHaveAttribute('href', '/login');
  });

  it('displays validation errors for empty, weak and mismatched fields', async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />, { route: '/register' });

    await user.click(screen.getByRole('button', { name: 'Create organisation account' }));

    expect(await screen.findByText('Enter your full name.')).toBeInTheDocument();
    expect(await screen.findByText('Enter your organisation name.')).toBeInTheDocument();
    expect(await screen.findByText('Email is required.')).toBeInTheDocument();
    expect(await screen.findByText('Use at least 12 characters.')).toBeInTheDocument();
    expect(await screen.findByText('Confirm your password.')).toBeInTheDocument();
    expect(authService.register).not.toHaveBeenCalled();

    await user.type(screen.getByLabelText('Full name'), 'Ada Lovelace');
    await user.type(screen.getByLabelText('Organisation name'), 'Northwind Circular');
    await user.type(screen.getByLabelText('Work email'), 'ada@example.com');
    await user.type(screen.getByLabelText('Password'), 'alllowercasepassword');
    await user.type(screen.getByLabelText('Confirm password'), 'different-password');
    await user.click(screen.getByRole('button', { name: 'Create organisation account' }));

    expect(
      await screen.findByText('Include at least one uppercase letter.'),
    ).toBeInTheDocument();
    expect(await screen.findByText('Passwords do not match.')).toBeInTheDocument();
    expect(authService.register).not.toHaveBeenCalled();
  });

  it('calls the API with valid data and navigates to login', async () => {
    const user = userEvent.setup();
    vi.mocked(authService.register).mockResolvedValue(TEST_USER);
    renderWithProviders(
      <>
        <RegisterPage />
        <LocationProbe />
      </>,
      { route: '/register' },
    );

    await fillValidRegistration(user);
    await user.click(screen.getByRole('button', { name: 'Create organisation account' }));

    await waitFor(() => {
      expect(authService.register).toHaveBeenCalledTimes(1);
    });
    // TanStack Query passes its mutation context as a second argument.
    expect(vi.mocked(authService.register).mock.calls[0]?.[0]).toEqual({
      full_name: 'Ada Lovelace',
      organisation_name: 'Northwind Circular',
      email: 'ada@example.com',
      password: 'CircuitTest!2026',
    });
    await waitFor(() => {
      expect(screen.getByTestId('location')).toHaveTextContent('/login?registered=1');
    });
    expect(useAuthStore.getState().status).toBe('unauthenticated');
  });

  it('displays an API conflict on the email field', async () => {
    const user = userEvent.setup();
    vi.mocked(authService.register).mockRejectedValue(
      new ApiRequestError('An account with this email address already exists.', {
        status: 409,
        code: 'email_already_registered',
      }),
    );
    renderWithProviders(<RegisterPage />, { route: '/register' });

    await fillValidRegistration(user);
    await user.click(screen.getByRole('button', { name: 'Create organisation account' }));

    expect(await screen.findByText('Registration failed')).toBeInTheDocument();
    expect(
      screen.getAllByText('An account with this email address already exists.').length,
    ).toBeGreaterThan(0);
    expect(screen.getByLabelText('Work email')).toHaveAttribute('aria-invalid', 'true');
  });
});
