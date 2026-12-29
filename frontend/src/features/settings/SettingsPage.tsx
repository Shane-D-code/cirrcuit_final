import { zodResolver } from '@hookform/resolvers/zod';
import { Building2, LogOut, ShieldCheck, UserRound } from 'lucide-react';
import { useEffect, useState } from 'react';
import { useForm } from 'react-hook-form';
import { z } from 'zod';
import { ErrorState } from '@/components/common/ErrorState';
import { LoadingState } from '@/components/common/LoadingState';
import { PageContainer } from '@/components/layout/PageContainer';
import { Alert } from '@/components/ui/Alert';
import { Badge } from '@/components/ui/Badge';
import { Button } from '@/components/ui/Button';
import { Card } from '@/components/ui/Card';
import { Input } from '@/components/ui/Input';
import { Textarea } from '@/components/ui/Textarea';
import { useLogout } from '@/hooks/useLogout';
import { useMyOrganisation, useUpdateOrganisation } from '@/hooks/useOrganisation';
import { useUpdateProfile } from '@/hooks/useUpdateProfile';
import { useAuthStore } from '@/stores/authStore';
import type { OrganisationUpdatePayload } from '@/types';
import { extractFieldErrors, getApiError } from '@/utils/apiError';
import { formatDateTime, formatRole } from '@/utils/format';

const profileSchema = z.object({
  full_name: z
    .string()
    .trim()
    .min(2, 'Enter your full name.')
    .max(120, 'Use 120 characters or fewer.'),
});

type ProfileFormValues = z.infer<typeof profileSchema>;

const organisationSchema = z.object({
  name: z
    .string()
    .trim()
    .min(2, 'Enter the organisation name.')
    .max(160, 'Use 160 characters or fewer.'),
  description: z.string().trim().max(1000, 'Use 1000 characters or fewer.'),
  industry_type: z.string().trim().max(100, 'Use 100 characters or fewer.'),
  country: z.string().trim().max(100, 'Use 100 characters or fewer.'),
});

type OrganisationFormValues = z.infer<typeof organisationSchema>;

export function SettingsPage() {
  const user = useAuthStore((state) => state.user);
  const organisationQuery = useMyOrganisation();
  const profileMutation = useUpdateProfile();
  const organisationMutation = useUpdateOrganisation();
  const logout = useLogout();

  const [profileError, setProfileError] = useState<string | null>(null);
  const [profileSaved, setProfileSaved] = useState(false);
  const [organisationError, setOrganisationError] = useState<string | null>(null);
  const [organisationSaved, setOrganisationSaved] = useState(false);

  const {
    register: registerProfile,
    handleSubmit: handleProfileSubmit,
    reset: resetProfile,
    setError: setProfileFieldError,
    formState: { errors: profileErrors },
  } = useForm<ProfileFormValues>({
    resolver: zodResolver(profileSchema),
    defaultValues: { full_name: user?.full_name ?? '' },
    mode: 'onSubmit',
  });

  const {
    register: registerOrganisation,
    handleSubmit: handleOrganisationSubmit,
    reset: resetOrganisation,
    setError: setOrganisationFieldError,
    formState: { errors: organisationErrors },
  } = useForm<OrganisationFormValues>({
    resolver: zodResolver(organisationSchema),
    defaultValues: { name: '', description: '', industry_type: '', country: '' },
    mode: 'onSubmit',
  });

  useEffect(() => {
    if (user) {
      resetProfile({ full_name: user.full_name });
    }
  }, [user, resetProfile]);

  const organisation = organisationQuery.data;
  useEffect(() => {
    if (organisation) {
      resetOrganisation({
        name: organisation.name,
        description: organisation.description ?? '',
        industry_type: organisation.industry_type ?? '',
        country: organisation.country ?? '',
      });
    }
  }, [organisation, resetOrganisation]);

  if (!user) {
    return null;
  }

  const isAdmin = user.role === 'ADMIN';

  const onProfileSubmit = handleProfileSubmit(async (values) => {
    setProfileError(null);
    setProfileSaved(false);
    try {
      await profileMutation.mutateAsync({ full_name: values.full_name });
      setProfileSaved(true);
    } catch (error) {
      const apiError = getApiError(error);
      const fieldErrors = extractFieldErrors(apiError);
      const fieldMessage = fieldErrors.full_name;
      if (fieldMessage) {
        setProfileFieldError('full_name', { type: 'server', message: fieldMessage });
        setProfileError('Please correct the highlighted field.');
      } else {
        setProfileError(apiError.message);
      }
    }
  });

  const onOrganisationSubmit = handleOrganisationSubmit(async (values) => {
    if (!isAdmin) {
      return;
    }
    setOrganisationError(null);
    setOrganisationSaved(false);
    const payload: OrganisationUpdatePayload = {
      name: values.name,
      description: values.description || null,
      industry_type: values.industry_type || null,
      country: values.country || null,
    };
    try {
      await organisationMutation.mutateAsync(payload);
      setOrganisationSaved(true);
    } catch (error) {
      const apiError = getApiError(error);
      const fieldErrors = extractFieldErrors(apiError);
      let hasFieldError = false;
      for (const field of ['name', 'description', 'industry_type', 'country'] as const) {
        const message = fieldErrors[field];
        if (message) {
          setOrganisationFieldError(field, { type: 'server', message });
          hasFieldError = true;
        }
      }
      setOrganisationError(
        hasFieldError ? 'Please correct the highlighted fields.' : apiError.message,
      );
    }
  });

  return (
    <PageContainer className="space-y-6">
      <div className="max-w-3xl">
        <p className="eyebrow">Workspace configuration</p>
        <h2 className="mt-2 text-2xl font-semibold tracking-tight text-circuit-text">
          Account and organisation
        </h2>
        <p className="mt-2 text-sm leading-relaxed text-circuit-muted">
          Manage your profile and the organisation record that anchors every CIRCUIT resource,
          analysis and audit event.
        </p>
      </div>

      <div className="grid gap-6 xl:grid-cols-2">
        <div className="space-y-6">
          <Card className="p-5 sm:p-6">
            <div className="flex items-start justify-between gap-3">
              <div>
                <div className="flex items-center gap-2">
                  <UserRound className="h-4 w-4 text-circuit-sage-dark" aria-hidden="true" />
                  <h3 className="text-base font-semibold text-circuit-text">Your profile</h3>
                </div>
                <p className="mt-1 text-xs text-circuit-muted">
                  Signed in as {user.email}
                </p>
              </div>
              <Badge variant="neutral">{formatRole(user.role)}</Badge>
            </div>

            {profileError ? (
              <Alert variant="error" title="Profile not updated" className="mt-4">
                {profileError}
              </Alert>
            ) : null}
            {profileSaved ? (
              <Alert variant="success" title="Profile updated" className="mt-4">
                Your display name has been saved.
              </Alert>
            ) : null}

            <form onSubmit={onProfileSubmit} noValidate className="mt-5 space-y-4">
              <Input
                id="settings-full-name"
                label="Full name"
                type="text"
                autoComplete="name"
                error={profileErrors.full_name?.message}
                {...registerProfile('full_name')}
              />
              <div className="grid gap-3 rounded-lg border border-circuit-border/70 bg-circuit-void/25 px-3.5 py-3 sm:grid-cols-2">
                <div>
                  <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                    Email
                  </p>
                  <p className="mt-1 truncate text-sm text-circuit-text">{user.email}</p>
                </div>
                <div>
                  <p className="font-mono text-[10px] uppercase tracking-[0.14em] text-circuit-faint">
                    Verification
                  </p>
                  <p className="mt-1 text-sm text-circuit-muted">
                    {user.is_verified ? 'Verified' : 'Not verified yet'}
                  </p>
                </div>
              </div>
              <Button type="submit" isLoading={profileMutation.isPending}>
                {profileMutation.isPending ? 'Saving…' : 'Save profile'}
              </Button>
            </form>
          </Card>

          <Card className="p-5 sm:p-6">
            <div className="flex items-center gap-2">
              <ShieldCheck className="h-4 w-4 text-circuit-sage-dark" aria-hidden="true" />
              <h3 className="text-base font-semibold text-circuit-text">Session</h3>
            </div>
            <p className="mt-1 text-xs text-circuit-muted">
              Access tokens are held in memory only; your session is restored from a secure
              HttpOnly refresh cookie.
            </p>
            <dl className="mt-4 space-y-3 border-y border-circuit-border/70 py-4 text-sm">
              <div className="flex items-center justify-between gap-4">
                <dt className="text-circuit-faint">Last sign-in</dt>
                <dd className="text-right text-circuit-text">
                  {formatDateTime(user.last_login_at)}
                </dd>
              </div>
              <div className="flex items-center justify-between gap-4">
                <dt className="text-circuit-faint">Organisation ID</dt>
                <dd className="max-w-[220px] truncate font-mono text-xs text-circuit-muted">
                  {user.organisation_id}
                </dd>
              </div>
            </dl>
            <Button
              variant="danger"
              className="mt-4"
              onClick={() => logout.mutate()}
              isLoading={logout.isPending}
            >
              <LogOut className="h-4 w-4" aria-hidden="true" />
              {logout.isPending ? 'Signing out…' : 'Sign out'}
            </Button>
          </Card>
        </div>

        <Card className="p-5 sm:p-6">
          <div className="flex items-start justify-between gap-3">
            <div>
              <div className="flex items-center gap-2">
                <Building2 className="h-4 w-4 text-circuit-sage-dark" aria-hidden="true" />
                <h3 className="text-base font-semibold text-circuit-text">Organisation</h3>
              </div>
              <p className="mt-1 text-xs text-circuit-muted">
                {organisation
                  ? `Workspace slug: ${organisation.slug}`
                  : 'The organisation record attached to your account.'}
              </p>
            </div>
            <Badge variant={isAdmin ? 'emerald' : 'neutral'}>
              {isAdmin ? 'Admin editable' : 'Read only'}
            </Badge>
          </div>

          {organisationQuery.isPending ? (
            <LoadingState label="Loading organisation…" className="py-10" />
          ) : organisationQuery.isError ? (
            <ErrorState
              compact
              className="mt-5"
              title="Organisation unavailable"
              message={getApiError(organisationQuery.error).message}
              onRetry={() => void organisationQuery.refetch()}
            />
          ) : (
            <>
              {!isAdmin ? (
                <Alert variant="info" className="mt-4">
                  Only organisation administrators can edit these details. You can review the current
                  configuration below.
                </Alert>
              ) : null}
              {organisationError ? (
                <Alert variant="error" title="Organisation not updated" className="mt-4">
                  {organisationError}
                </Alert>
              ) : null}
              {organisationSaved ? (
                <Alert variant="success" title="Organisation updated" className="mt-4">
                  Your organisation details have been saved and an audit event was recorded.
                </Alert>
              ) : null}

              <form onSubmit={onOrganisationSubmit} noValidate className="mt-5 space-y-4">
                <Input
                  id="settings-org-name"
                  label="Organisation name"
                  type="text"
                  autoComplete="organization"
                  disabled={!isAdmin}
                  error={organisationErrors.name?.message}
                  {...registerOrganisation('name')}
                />
                <Textarea
                  id="settings-org-description"
                  label="Description"
                  placeholder="What does your organisation do, and where does it operate?"
                  disabled={!isAdmin}
                  error={organisationErrors.description?.message}
                  {...registerOrganisation('description')}
                />
                <div className="grid gap-4 sm:grid-cols-2">
                  <Input
                    id="settings-org-industry"
                    label="Industry type"
                    type="text"
                    placeholder="Manufacturing"
                    disabled={!isAdmin}
                    error={organisationErrors.industry_type?.message}
                    {...registerOrganisation('industry_type')}
                  />
                  <Input
                    id="settings-org-country"
                    label="Country"
                    type="text"
                    placeholder="GB"
                    disabled={!isAdmin}
                    error={organisationErrors.country?.message}
                    {...registerOrganisation('country')}
                  />
                </div>
                {isAdmin ? (
                  <Button type="submit" isLoading={organisationMutation.isPending}>
                    {organisationMutation.isPending ? 'Saving…' : 'Save organisation'}
                  </Button>
                ) : (
                  <p className="text-xs leading-relaxed text-circuit-faint">
                    Contact an organisation administrator to change these fields.
                  </p>
                )}
              </form>
            </>
          )}
        </Card>
      </div>
    </PageContainer>
  );
}
