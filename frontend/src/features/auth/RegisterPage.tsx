import { zodResolver } from '@hookform/resolvers/zod';
import { useMutation } from '@tanstack/react-query';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { Link, useNavigate } from 'react-router-dom';
import { z } from 'zod';
import { AuthLayout } from '@/components/layout/AuthLayout';
import { Alert } from '@/components/ui/Alert';
import { Button } from '@/components/ui/Button';
import { Input } from '@/components/ui/Input';
import { authService } from '@/services/auth.service';
import { useAuthStore } from '@/stores/authStore';
import { extractFieldErrors, getApiError } from '@/utils/apiError';

const registerSchema = z
  .object({
    full_name: z
      .string()
      .trim()
      .min(2, 'Enter your full name.')
      .max(120, 'Use 120 characters or fewer.'),
    organisation_name: z
      .string()
      .trim()
      .min(2, 'Enter your organisation name.')
      .max(160, 'Use 160 characters or fewer.'),
    email: z.string().trim().min(1, 'Email is required.').email('Enter a valid email address.'),
    password: z
      .string()
      .min(12, 'Use at least 12 characters.')
      .max(128, 'Use 128 characters or fewer.')
      .regex(/[a-z]/, 'Include at least one lowercase letter.')
      .regex(/[A-Z]/, 'Include at least one uppercase letter.')
      .regex(/\d/, 'Include at least one digit.'),
    confirm_password: z.string().min(1, 'Confirm your password.'),
  })
  .refine((values) => values.password === values.confirm_password, {
    message: 'Passwords do not match.',
    path: ['confirm_password'],
  });

type RegisterFormValues = z.infer<typeof registerSchema>;

const REGISTER_FIELDS = ['full_name', 'organisation_name', 'email', 'password'] as const;
type RegisterField = (typeof REGISTER_FIELDS)[number];

export function RegisterPage() {
  const navigate = useNavigate();
  const status = useAuthStore((state) => state.status);
  const [apiError, setApiError] = useState<string | null>(null);

  useEffect(() => {
    if (status === 'authenticated') {
      navigate('/', { replace: true });
    }
  }, [status, navigate]);

  const registerMutation = useMutation({
    mutationFn: authService.register,
  });

  const {
    register,
    handleSubmit,
    setError,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      full_name: '',
      organisation_name: '',
      email: '',
      password: '',
      confirm_password: '',
    },
    mode: 'onSubmit',
  });

  const onSubmit = handleSubmit(async (values) => {
    setApiError(null);
    try {
      await registerMutation.mutateAsync({
        full_name: values.full_name,
        organisation_name: values.organisation_name,
        email: values.email,
        password: values.password,
      });
      navigate('/login?registered=1', { replace: true });
    } catch (error) {
      const apiRequestError = getApiError(error);
      if (apiRequestError.code === 'email_already_registered') {
        setError('email', { type: 'server', message: apiRequestError.message });
        setApiError(apiRequestError.message);
        return;
      }
      if (apiRequestError.code === 'validation_error') {
        const fieldErrors = extractFieldErrors(apiRequestError);
        let hasFieldError = false;
        for (const field of REGISTER_FIELDS) {
          const message = fieldErrors[field as RegisterField];
          if (message) {
            setError(field, { type: 'server', message });
            hasFieldError = true;
          }
        }
        setApiError(hasFieldError ? 'Please correct the highlighted fields.' : apiRequestError.message);
        return;
      }
      setApiError(apiRequestError.message);
    }
  });

  return (
    <AuthLayout>
      <div>
        <p className="eyebrow">Organisation onboarding</p>
        <h1 className="mt-2 text-2xl font-semibold tracking-tight text-circuit-text sm:text-3xl">
          Create your workspace
        </h1>
        <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
          Set up your organisation and administrator account. You can invite the rest of your team
          in a later batch.
        </p>
      </div>

      {apiError ? (
        <Alert variant="error" title="Registration failed" className="mt-6">
          {apiError}
        </Alert>
      ) : null}

      <form onSubmit={onSubmit} noValidate className="mt-6 space-y-4">
        <Input
          id="register-full-name"
          label="Full name"
          type="text"
          autoComplete="name"
          placeholder="Ada Lovelace"
          error={errors.full_name?.message}
          {...register('full_name')}
        />
        <Input
          id="register-organisation-name"
          label="Organisation name"
          type="text"
          autoComplete="organization"
          placeholder="Northwind Circular Ltd"
          error={errors.organisation_name?.message}
          {...register('organisation_name')}
        />
        <Input
          id="register-email"
          label="Work email"
          type="email"
          autoComplete="email"
          placeholder="you@company.com"
          error={errors.email?.message}
          {...register('email')}
        />
        <Input
          id="register-password"
          label="Password"
          type="password"
          autoComplete="new-password"
          placeholder="Create a strong password"
          hint="At least 12 characters, including uppercase, lowercase and a digit."
          error={errors.password?.message}
          {...register('password')}
        />
        <Input
          id="register-confirm-password"
          label="Confirm password"
          type="password"
          autoComplete="new-password"
          placeholder="Repeat your password"
          error={errors.confirm_password?.message}
          {...register('confirm_password')}
        />
        <Button
          type="submit"
          size="lg"
          className="mt-2 w-full"
          isLoading={registerMutation.isPending}
        >
          {registerMutation.isPending ? 'Creating account…' : 'Create organisation account'}
        </Button>
      </form>

      <p className="mt-6 text-center text-sm text-circuit-muted">
        Already have an account?{' '}
        <Link
          to="/login"
          className="font-medium text-circuit-sage-dark underline-offset-4 transition-colors hover:text-circuit-sage-dark hover:underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-circuit-sage/40"
        >
          Sign in
        </Link>
      </p>
    </AuthLayout>
  );
}
