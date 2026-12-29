import { apiClient } from '@/services/api';
import { BUSINESS_TYPES } from '@/types';
import type {
  BusinessTypeOption,
  EvidenceAccessGrant,
  EvidenceAccessGrantCreateInput,
  Invitation,
  InvitationAcceptInput,
  InvitationCreateInput,
  Membership,
  MembershipCreateInput,
  MembershipSwitchInput,
  MembershipUpdateInput,
  OrganisationVerification,
  OrganisationVerificationReviewInput,
  OrganisationVerificationSubmitInput,
  Permit,
  PermitCreateInput,
  PermitReviewInput,
  PermitUpdateInput,
} from '@/types';

export const governanceService = {
  // --- Membership ---
  async listMemberships(
    organisationId?: string
  ): Promise<Membership[]> {
    const params = organisationId ? { organisation_id: organisationId } : {};
    const response = await apiClient.get<Membership[]>('/memberships', {
      params,
    });
    return response.data;
  },

  async listMyMemberships(): Promise<Membership[]> {
    const response = await apiClient.get<Membership[]>('/memberships/me');
    return response.data;
  },

  async createMembership(
    input: MembershipCreateInput
  ): Promise<Membership> {
    const response = await apiClient.post<Membership>(
      '/memberships',
      input
    );
    return response.data;
  },

  async updateMembership(
    membershipId: string,
    input: MembershipUpdateInput
  ): Promise<Membership> {
    const response = await apiClient.patch<Membership>(
      `/memberships/${membershipId}`,
      input
    );
    return response.data;
  },

  async revokeMembership(membershipId: string): Promise<Membership> {
    const response = await apiClient.post<Membership>(
      `/memberships/${membershipId}/revoke`
    );
    return response.data;
  },

  async switchOrganisation(
    input: MembershipSwitchInput
  ): Promise<{
    organisation_id: string;
    membership_id: string;
    role: string;
    message: string;
  }> {
    const response = await apiClient.post('/memberships/switch', input);
    return response.data;
  },

  // --- Invitations ---
  async listInvitations(organisationId: string): Promise<Invitation[]> {
    const response = await apiClient.get<Invitation[]>('/invitations', {
      params: { organisation_id: organisationId },
    });
    return response.data;
  },

  async listPendingInvitations(organisationId: string): Promise<Invitation[]> {
    const response = await apiClient.get<Invitation[]>('/invitations/pending', {
      params: { organisation_id: organisationId },
    });
    return response.data;
  },

  async createInvitation(
    input: InvitationCreateInput
  ): Promise<{
    invitation: Invitation;
    token: string;
    message: string;
  }> {
    const response = await apiClient.post('/invitations', input);
    return response.data;
  },

  async acceptInvitation(
    input: InvitationAcceptInput
  ): Promise<{
    membership_id: string;
    organisation_id: string;
    role: string;
    message: string;
  }> {
    const response = await apiClient.post('/invitations/accept', input);
    return response.data;
  },

  async revokeInvitation(invitationId: string): Promise<void> {
    await apiClient.post(`/invitations/${invitationId}/revoke`);
  },

  // --- Organisation Verification ---
  async getMyVerification(): Promise<OrganisationVerification> {
    const response = await apiClient.get<OrganisationVerification>(
      '/verification/me'
    );
    return response.data;
  },

  async getVerification(organisationId: string): Promise<OrganisationVerification> {
    const response = await apiClient.get<OrganisationVerification>(
      `/verification/${organisationId}`
    );
    return response.data;
  },

  async submitForVerification(
    input: OrganisationVerificationSubmitInput
  ): Promise<OrganisationVerification> {
    const response = await apiClient.post<OrganisationVerification>(
      '/verification/submit',
      input
    );
    return response.data;
  },

  async startReview(organisationId: string): Promise<OrganisationVerification> {
    const response = await apiClient.post<OrganisationVerification>(
      `/verification/${organisationId}/start-review`
    );
    return response.data;
  },

  async reviewVerification(
    organisationId: string,
    input: OrganisationVerificationReviewInput
  ): Promise<OrganisationVerification> {
    const response = await apiClient.post<OrganisationVerification>(
      `/verification/${organisationId}/review`,
      input
    );
    return response.data;
  },

  async listVerificationQueue(status?: string): Promise<OrganisationVerification[]> {
    const response = await apiClient.get<OrganisationVerification[]>(
      '/verification/queue',
      { params: { status } }
    );
    return response.data;
  },

  // --- Permits ---
  async listPermits(organisationId?: string): Promise<Permit[]> {
    const params = organisationId ? { organisation_id: organisationId } : {};
    const response = await apiClient.get<Permit[]>('/permits', { params });
    return response.data;
  },

  async getPermit(permitId: string): Promise<Permit> {
    const response = await apiClient.get<Permit>(`/permits/${permitId}`);
    return response.data;
  },

  async createPermit(input: PermitCreateInput): Promise<Permit> {
    const response = await apiClient.post<Permit>('/permits', input);
    return response.data;
  },

  async updatePermit(
    permitId: string,
    input: PermitUpdateInput
  ): Promise<Permit> {
    const response = await apiClient.patch<Permit>(
      `/permits/${permitId}`,
      input
    );
    return response.data;
  },

  async reviewPermit(
    permitId: string,
    input: PermitReviewInput
  ): Promise<Permit> {
    const response = await apiClient.post<Permit>(
      `/permits/${permitId}/review`,
      input
    );
    return response.data;
  },

  async listExpiringPermits(days: number = 30): Promise<Permit[]> {
    const response = await apiClient.get<Permit[]>('/permits/expiring', {
      params: { days },
    });
    return response.data;
  },

  async listExpiredPermits(): Promise<Permit[]> {
    const response = await apiClient.get<Permit[]>('/permits/expired');
    return response.data;
  },

  // --- Evidence Access Grants ---
  async listGrantsForDocument(documentId: string): Promise<EvidenceAccessGrant[]> {
    const response = await apiClient.get<EvidenceAccessGrant[]>(
      '/evidence-access-grants',
      { params: { document_id: documentId } }
    );
    return response.data;
  },

  async listActiveGrantsForDocument(
    documentId: string
  ): Promise<EvidenceAccessGrant[]> {
    const response = await apiClient.get<EvidenceAccessGrant[]>(
      '/evidence-access-grants/active',
      { params: { document_id: documentId } }
    );
    return response.data;
  },

  async createGrant(
    input: EvidenceAccessGrantCreateInput
  ): Promise<EvidenceAccessGrant> {
    const response = await apiClient.post<EvidenceAccessGrant>(
      '/evidence-access-grants',
      input
    );
    return response.data;
  },

  async revokeGrant(grantId: string): Promise<void> {
    await apiClient.post(`/evidence-access-grants/${grantId}/revoke`);
  },

  // --- Reference data ---
  getBusinessTypes(): BusinessTypeOption[] {
    return BUSINESS_TYPES;
  },
};
