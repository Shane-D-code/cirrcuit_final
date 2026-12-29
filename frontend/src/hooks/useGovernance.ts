import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { governanceService } from '@/services/governance.service';
import type {
  Membership,
  MembershipCreateInput,
  MembershipSwitchInput,
  MembershipUpdateInput,
  InvitationCreateInput,
  OrganisationVerification,
  OrganisationVerificationSubmitInput,
  OrganisationVerificationReviewInput,
  Permit,
  PermitCreateInput,
  PermitReviewInput,
  PermitUpdateInput,
  EvidenceAccessGrant,
  EvidenceAccessGrantCreateInput,
} from '@/types/governance';

// ---------------------------------------------------------------------------
// Membership hooks
// ---------------------------------------------------------------------------

export function useMemberships(organisationId?: string) {
  return useQuery({
    queryKey: ['memberships', organisationId],
    queryFn: () => governanceService.listMemberships(organisationId),
    staleTime: 60_000,
  });
}

export function useMyMemberships() {
  return useQuery({
    queryKey: ['memberships', 'me'],
    queryFn: governanceService.listMyMemberships,
    staleTime: 60_000,
  });
}

export function useCreateMembership() {
  const queryClient = useQueryClient();

  return useMutation<
    Membership,
    Error,
    MembershipCreateInput
  >({
    mutationFn: governanceService.createMembership,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['memberships'] });
    },
  });
}

export function useUpdateMembership() {
  const queryClient = useQueryClient();

  return useMutation<
    Membership,
    Error,
    { membershipId: string; input: MembershipUpdateInput }
  >({
    mutationFn: ({ membershipId, input }) =>
      governanceService.updateMembership(membershipId, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['memberships'] });
    },
  });
}

export function useRevokeMembership() {
  const queryClient = useQueryClient();

  return useMutation<Membership, Error, string>({
    mutationFn: governanceService.revokeMembership,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['memberships'] });
    },
  });
}

export function useSwitchOrganisation() {
  return useMutation<
    Awaited<ReturnType<typeof governanceService.switchOrganisation>>,
    Error,
    MembershipSwitchInput
  >({
    mutationFn: governanceService.switchOrganisation,
  });
}

// ---------------------------------------------------------------------------
// Invitation hooks
// ---------------------------------------------------------------------------

export function useInvitations(organisationId: string) {
  return useQuery({
    queryKey: ['invitations', organisationId],
    queryFn: () => governanceService.listInvitations(organisationId),
    enabled: !!organisationId,
  });
}

export function usePendingInvitations(organisationId: string) {
  return useQuery({
    queryKey: ['invitations', 'pending', organisationId],
    queryFn: () => governanceService.listPendingInvitations(organisationId),
    enabled: !!organisationId,
  });
}

export function useCreateInvitation() {
  const queryClient = useQueryClient();

  return useMutation<
    Awaited<ReturnType<typeof governanceService.createInvitation>>,
    Error,
    InvitationCreateInput
  >({
    mutationFn: governanceService.createInvitation,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
  });
}

export function useAcceptInvitation() {
  return useMutation<
    Awaited<ReturnType<typeof governanceService.acceptInvitation>>,
    Error,
    { token: string }
  >({
    mutationFn: ({ token }) => governanceService.acceptInvitation({ token }),
  });
}

export function useRevokeInvitation() {
  const queryClient = useQueryClient();

  return useMutation<void, Error, string>({
    mutationFn: governanceService.revokeInvitation,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['invitations'] });
    },
  });
}

// ---------------------------------------------------------------------------
// Verification hooks
// ---------------------------------------------------------------------------

export function useMyVerification() {
  return useQuery({
    queryKey: ['verification', 'me'],
    queryFn: governanceService.getMyVerification,
    staleTime: 60_000,
  });
}

export function useVerification(organisationId: string) {
  return useQuery({
    queryKey: ['verification', organisationId],
    queryFn: () => governanceService.getVerification(organisationId),
    enabled: !!organisationId,
  });
}

export function useSubmitVerification() {
  const queryClient = useQueryClient();

  return useMutation<
    OrganisationVerification,
    Error,
    OrganisationVerificationSubmitInput
  >({
    mutationFn: governanceService.submitForVerification,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['verification'] });
    },
  });
}

export function useStartVerificationReview() {
  const queryClient = useQueryClient();

  return useMutation<
    OrganisationVerification,
    Error,
    string
  >({
    mutationFn: governanceService.startReview,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['verification'] });
    },
  });
}

export function useReviewVerification() {
  const queryClient = useQueryClient();

  return useMutation<
    OrganisationVerification,
    Error,
    { organisationId: string; input: OrganisationVerificationReviewInput }
  >({
    mutationFn: ({ organisationId, input }) =>
      governanceService.reviewVerification(organisationId, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['verification'] });
    },
  });
}

export function useVerificationQueue(status?: string) {
  return useQuery({
    queryKey: ['verification', 'queue', status],
    queryFn: () => governanceService.listVerificationQueue(status),
    staleTime: 60_000,
  });
}

// ---------------------------------------------------------------------------
// Permit hooks
// ---------------------------------------------------------------------------

export function usePermits(organisationId?: string) {
  return useQuery({
    queryKey: ['permits', organisationId],
    queryFn: () => governanceService.listPermits(organisationId),
  });
}

export function usePermit(permitId: string) {
  return useQuery({
    queryKey: ['permits', permitId],
    queryFn: () => governanceService.getPermit(permitId),
    enabled: !!permitId,
  });
}

export function useCreatePermit() {
  const queryClient = useQueryClient();

  return useMutation<
    Permit,
    Error,
    PermitCreateInput
  >({
    mutationFn: governanceService.createPermit,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['permits'] });
    },
  });
}

export function useUpdatePermit() {
  const queryClient = useQueryClient();

  return useMutation<
    Permit,
    Error,
    { permitId: string; input: PermitUpdateInput }
  >({
    mutationFn: ({ permitId, input }) =>
      governanceService.updatePermit(permitId, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['permits'] });
    },
  });
}

export function useReviewPermit() {
  const queryClient = useQueryClient();

  return useMutation<
    Permit,
    Error,
    { permitId: string; input: PermitReviewInput }
  >({
    mutationFn: ({ permitId, input }) =>
      governanceService.reviewPermit(permitId, input),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['permits'] });
    },
  });
}

export function useExpiringPermits(days?: number) {
  return useQuery({
    queryKey: ['permits', 'expiring', days],
    queryFn: () => governanceService.listExpiringPermits(days),
  });
}

export function useExpiredPermits() {
  return useQuery({
    queryKey: ['permits', 'expired'],
    queryFn: governanceService.listExpiredPermits,
  });
}

// ---------------------------------------------------------------------------
// Evidence access grant hooks
// ---------------------------------------------------------------------------

export function useGrantsForDocument(documentId: string) {
  return useQuery({
    queryKey: ['evidence-access-grants', documentId],
    queryFn: () => governanceService.listGrantsForDocument(documentId),
    enabled: !!documentId,
  });
}

export function useActiveGrantsForDocument(documentId: string) {
  return useQuery({
    queryKey: ['evidence-access-grants', 'active', documentId],
    queryFn: () => governanceService.listActiveGrantsForDocument(documentId),
    enabled: !!documentId,
  });
}

export function useCreateGrant() {
  const queryClient = useQueryClient();

  return useMutation<
    EvidenceAccessGrant,
    Error,
    EvidenceAccessGrantCreateInput
  >({
    mutationFn: governanceService.createGrant,
    onSuccess: (data) => {
      queryClient.invalidateQueries({
        queryKey: ['evidence-access-grants', data.document_id],
      });
    },
  });
}

export function useRevokeGrant() {
  const queryClient = useQueryClient();

  return useMutation<void, Error, string>({
    mutationFn: governanceService.revokeGrant,
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['evidence-access-grants'] });
    },
  });
}
