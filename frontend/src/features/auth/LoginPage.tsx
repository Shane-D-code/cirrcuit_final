import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useLocation, useNavigate, useSearchParams } from 'react-router-dom';
import { z } from 'zod';
import { AuthLayout } from '@/components/layout/AuthLayout';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';
import { extractFieldErrors, getApiError } from '@/utils/apiError';

const loginSchema = z.object({
  email: z.string().trim().min(1, 'Email is required.').email('Enter a valid email address.'),
  password: z.string().min(1, 'Password is required.'),
});

type LoginFormValues = z.infer<typeof loginSchema>;

interface RedirectState {
  from?: {
    pathname?: string;
    search?: string;
  };
}

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [searchParams] = useSearchParams();
  const registered = searchParams.get('registered') === '1';
  const status = useAuthStore((state) => state.status);
  const setSession = useAuthStore((state) => state.setSession);
  const [apiError, setApiError] = useState<string | null>(null);

  const redirectState = location.state as RedirectState | null;
  const from = redirectState?.from;
  const redirectTo = from?.pathname ? `${from.pathname}${from.search ?? ''}` : '/';

  useEffect(() => {
    if (status === 'authenticated') {
      navigate(redirectTo, { replace: true });
    }
  }, [status, navigate, redirectTo]);

  const loginMutation = useMutation({
    mutationFn: authService.login,
  });

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { email: '', password: '' },
    mode: 'onSubmit',
  });

  const onSubmit = handleSubmit(async (values) => {
    setApiError(null);
    try {
      const session = await loginMutation.mutateAsync(values);
      setSession(session);
    } catch (error) {
      const apiRequestError = getApiError(error);
      if (apiRequestError.code === 'validation_error') {
        const fieldErrors = extractFieldErrors(apiRequestError);
        let hasFieldError = false;
        for (const field of ['email', 'password'] as const) {
          const message = fieldErrors[field];
          if (message) {
            setError(field, { type: 'server', message });
            hasFieldError = true;
          }
        }
        setApiError(hasFieldError ? 'Please correct the highlighted fields.' : apiRequestError.message);
        return;
      }
      setApiError(apiRequestError.message);
      // On invalid credentials, surface the message as a field-level hint without
      // confirming whether the email address exists.
      if (apiRequestError.status === 401) {
        setError('password', { type: 'server', message: 'Check your email address and password.' });
      }
    }
  });

  return (
    <AuthLayout>
      <div>
        <p className="eyebrow">Secure access</p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
          Welcome back
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
          Sign in to your organisation&apos;s CIRCUIT workspace.
        </p>
      </div>

      {registered ? (
        <Alert variant="success" title="Account created" className="mt-6">
          Your organisation workspace is ready. Sign in with your new credentials.
        </Alert>
      ) : null}

      {apiError ? (
        <Alert variant="error" title="Sign-in failed" className="mt-6">
          {apiError}
        </Alert>
      ) : null}

      <form onSubmit={onSubmit} noValidate className="mt-6 space-y-5">
        <Input
          id="login-email"
          label="Email address"
          type="email"
          autoComplete="email"
          placeholder="you@company.com"
          error={errors.email?.message}
          {...register('email')}
        />
        <Input
          id="login-password"
          label="Password"
          type="password"
          autoComplete="current-password"
          placeholder="Enter your password"
          error={errors.password?.message}
          {...register('password')}
        />
        <Button type="submit" size="lg" className="w-full" isLoading={loginMutation.isPending}>
          {loginMutation.isPending ? 'Signing in…' : 'Sign in'}
        </Button>
      </form>

      <p className="mt-7 text-center text-sm text-circuit-muted">
        New to CIRCUIT?{' '}
        <Link
          to="/register"
          className="font-medium text-circuit-sage-dark underline-offset-4 transition-colors hover:text-circuit-sage-dark hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-sage/40"
        >
          Create an organisation account
        </Link>
      </p>
    </AuthLayout>
  );
}
