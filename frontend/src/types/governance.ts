export type MembershipStatus = 'PENDING' | 'ACTIVE' | 'SUSPENDED' | 'REVOKED' | 'EXPIRED';

export interface Membership {
  id: string;
  user_id: string;
  organisation_id: string;
  status: MembershipStatus;
  role: string;
  invited_by_user_id: string | null;
  invited_at: string | null;
  accepted_at: string | null;
  expires_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface MembershipCreateInput {
  user_id: string;
  organisation_id: string;
  role?: string;
  status?: MembershipStatus;
  expires_at?: string | null;
}

export interface MembershipUpdateInput {
  status?: MembershipStatus;
  role?: string;
  expires_at?: string | null;
}

export interface MembershipSwitchInput {
  organisation_id: string;
}

export type BusinessType = 'WASTE_GENERATOR' | 'BUYER' | 'RECYCLER' | 'TRANSPORTER';

export interface BusinessTypeOption {
  value: BusinessType;
  label: string;
}

export const BUSINESS_TYPES: BusinessTypeOption[] = [
  { value: 'WASTE_GENERATOR', label: 'Waste Generator' },
  { value: 'BUYER', label: 'Buyer' },
  { value: 'RECYCLER', label: 'Recycler' },
  { value: 'TRANSPORTER', label: 'Transporter' },
];

export interface Invitation {
  id: string;
  organisation_id: string;
  email: string;
  role: string;
  invited_by_user_id: string;
  token: string;
  expires_at: string;
  accepted_at: string | null;
  accepted_by_user_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface InvitationCreateInput {
  email: string;
  role?: string;
  expires_in_days?: number;
}

export interface InvitationAcceptInput {
  token: string;
}

export interface OrganisationVerification {
  id: string;
  legal_name: string | null;
  registration_number: string | null;
  organisation_type: string | null;
  registered_address: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  verification_status: string;
  verification_documents: Record<string, unknown>[] | null;
  submitted_by_user_id: string | null;
  reviewer_user_id: string | null;
  reviewed_at: string | null;
  rejection_reason: string | null;
  verification_history: Record<string, unknown>[] | null;
  created_at: string;
  updated_at: string;
}

export interface OrganisationVerificationSubmitInput {
  legal_name?: string | null;
  registration_number?: string | null;
  organisation_type?: string | null;
  registered_address?: string | null;
  contact_email?: string | null;
  contact_phone?: string | null;
  verification_documents?: Record<string, unknown>[] | null;
}

export interface OrganisationVerificationReviewInput {
  verification_status: string;
  rejection_reason?: string | null;
  reviewer_notes?: string | null;
}

export type PermitType =
  | 'WASTE_CARRIER'
  | 'WASTE_BROKER'
  | 'ENVIRONMENTAL_PERMIT'
  | 'DISCHARGE_CONSENT'
  | 'AIR_QUALITY_PERMIT'
  | 'HAZARDOUS_MATERIALS'
  | 'TRANSPORT_LICENCE'
  | 'PLANNING_PERMISSION'
  | 'OTHER';

export type PermitReviewStatus =
  | 'PENDING'
  | 'UNDER_REVIEW'
  | 'APPROVED'
  | 'REJECTED'
  | 'EXPIRED';

export interface Permit {
  id: string;
  facility_id: string;
  organisation_id: string;
  permit_type: PermitType;
  permit_reference: string;
  issuing_authority: string;
  issue_date: string;
  expiry_date: string;
  supporting_document_id: string | null;
  review_status: PermitReviewStatus;
  requirement_metadata: Record<string, unknown> | null;
  created_at: string;
  updated_at: string;
}

export interface PermitCreateInput {
  facility_id: string;
  permit_type: PermitType;
  permit_reference: string;
  issuing_authority: string;
  issue_date: string;
  expiry_date: string;
  supporting_document_id?: string | null;
  review_status?: PermitReviewStatus;
  requirement_metadata?: Record<string, unknown> | null;
}

export interface PermitUpdateInput {
  permit_type?: PermitType;
  permit_reference?: string;
  issuing_authority?: string;
  issue_date?: string;
  expiry_date?: string;
  supporting_document_id?: string | null;
  review_status?: PermitReviewStatus;
  requirement_metadata?: Record<string, unknown> | null;
}

export interface PermitReviewInput {
  review_status: PermitReviewStatus;
  rejection_reason?: string | null;
}

export interface EvidenceAccessGrant {
  id: string;
  document_id: string;
  grantee_organisation_id: string;
  grantee_user_id: string | null;
  transaction_id: string | null;
  granted_by_user_id: string;
  expires_at: string;
  revoked_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface EvidenceAccessGrantCreateInput {
  document_id: string;
  grantee_organisation_id: string;
  grantee_user_id?: string | null;
  transaction_id?: string | null;
  expires_in_days?: number;
}
