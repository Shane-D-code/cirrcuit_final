import type { QuantityUnit } from '@/types/listing';
import type { BadgeVariant } from '@/components/ui/Badge';

export type QuoteRequestStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'EXPIRED'
  | 'CANCELLED'
  | 'AWARDED';

export type OfferStatus =
  | 'DRAFT'
  | 'SUBMITTED'
  | 'ACCEPTED'
  | 'REJECTED'
  | 'WITHDRAWN'
  | 'EXPIRED'
  | 'SUPERSEDED';

export type OrderStatus =
  | 'DRAFT'
  | 'OFFERED'
  | 'ACCEPTED'
  | 'SCHEDULED'
  | 'IN_TRANSIT'
  | 'DELIVERED'
  | 'RECEIVED'
  | 'CLOSED'
  | 'CANCELLED'
  | 'DISPUTED';

export type CommercialParty = 'buyer' | 'seller';

export type NotificationType =
  | 'QUOTE_RECEIVED'
  | 'OFFER_SUBMITTED'
  | 'COUNTEROFFER_RECEIVED'
  | 'OFFER_ACCEPTED'
  | 'OFFER_EXPIRED'
  | 'ORDER_CREATED'
  | 'ORDER_CANCELLED';

export type NotificationStatus = 'PENDING' | 'SENT' | 'FAILED';

export interface QuoteRequest {
  id: string;
  organisation_id: string;
  seller_organisation_id: string;
  supply_listing_id: string;
  demand_listing_id: string;
  match_result_id: string | null;
  match_decision_id: string | null;
  requested_quantity: string;
  target_price: string | null;
  currency: string;
  delivery_terms: string;
  requested_delivery_date: string;
  additional_requirements: string | null;
  expiry_date: string;
  status: QuoteRequestStatus;
  version: number;
  submitted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OfferRevision {
  id: string;
  quote_request_id: string;
  organisation_id: string;
  revision_number: number;
  supersedes_revision_id: string | null;
  status: OfferStatus;
  material_price: string;
  quantity: string;
  unit: QuantityUnit;
  freight: string;
  handling: string;
  taxes: string;
  supplier_contribution: string;
  total_estimated_price: string;
  currency: string;
  delivery_terms: string | null;
  validity_days: number | null;
  expires_at: string | null;
  additional_conditions: string | null;
  submitted_by_user_id: string | null;
  submitted_at: string | null;
  accepted_by_user_id: string | null;
  accepted_at: string | null;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface Order {
  id: string;
  organisation_id: string;
  buyer_organisation_id: string;
  seller_organisation_id: string;
  quote_request_id: string | null;
  offer_id: string | null;
  offer_revision_number: number;
  supply_listing_id: string;
  demand_listing_id: string;
  material_profile_id: string;
  material_profile_version: string;
  assessment_snapshot: Record<string, unknown>;
  evidence_references: Array<Record<string, unknown>>;
  compliance_references: Array<Record<string, unknown>>;
  quantity: string;
  quantity_unit: QuantityUnit;
  price_breakdown: Record<string, unknown>;
  delivery_terms: string;
  requested_delivery_date: string;
  status: OrderStatus;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface OrderHistoryEntry {
  id: string;
  from_status: OrderStatus | null;
  to_status: OrderStatus;
  actor_user_id: string | null;
  actor_organisation_id: string;
  action: string;
  metadata: Record<string, unknown>;
  created_at: string;
}

export interface NotificationEvent {
  id: string;
  organisation_id: string;
  actor_user_id: string | null;
  actor_organisation_id: string;
  type: NotificationType;
  entity_type: string;
  entity_id: string | null;
  payload: Record<string, unknown>;
  status: NotificationStatus;
  attempts: number;
  max_attempts: number;
  last_error: string | null;
  created_at: string;
  sent_at: string | null;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface QuoteRequestCreateInput {
  seller_organisation_id: string;
  supply_listing_id: string;
  demand_listing_id: string;
  match_result_id?: string;
  match_decision_id?: string;
  requested_quantity: string;
  target_price?: string;
  currency?: string;
  delivery_terms: string;
  requested_delivery_date: string;
  additional_requirements?: string;
  expiry_date: string;
}

export interface OfferCreateInput {
  material_price: string;
  quantity: string;
  unit: QuantityUnit;
  freight?: string;
  handling?: string;
  taxes?: string;
  supplier_contribution?: string;
  total_estimated_price: string;
  currency?: string;
  delivery_terms?: string;
  validity_days?: number;
  expires_at?: string;
  additional_conditions?: string;
}

export interface OfferCounterofferInput {
  material_price?: string;
  quantity?: string;
  unit?: QuantityUnit;
  freight?: string;
  handling?: string;
  taxes?: string;
  supplier_contribution?: string;
  total_estimated_price?: string;
  currency?: string;
  delivery_terms?: string;
  validity_days?: number;
  expires_at?: string;
  additional_conditions?: string;
}

export interface CommercialListParams {
  status?: string;
  role?: string;
  type?: string;
  page?: number;
  page_size?: number;
}

// ---------------------------------------------------------------------------
// Status presentation & lifecycle helpers (mirror backend state machines)
// ---------------------------------------------------------------------------

export const QUOTE_REQUEST_STATUS_TONES: Record<QuoteRequestStatus, BadgeVariant> = {
  DRAFT: 'neutral',
  SUBMITTED: 'indigo',
  AWARDED: 'success',
  EXPIRED: 'warning',
  CANCELLED: 'muted',
};

export const OFFER_STATUS_TONES: Record<OfferStatus, BadgeVariant> = {
  DRAFT: 'neutral',
  SUBMITTED: 'indigo',
  ACCEPTED: 'success',
  REJECTED: 'error',
  WITHDRAWN: 'muted',
  EXPIRED: 'warning',
  SUPERSEDED: 'muted',
};

export const ORDER_STATUS_TONES: Record<OrderStatus, BadgeVariant> = {
  DRAFT: 'neutral',
  OFFERED: 'indigo',
  ACCEPTED: 'success',
  SCHEDULED: 'green',
  IN_TRANSIT: 'indigo',
  DELIVERED: 'green',
  RECEIVED: 'green',
  CLOSED: 'success',
  CANCELLED: 'muted',
  DISPUTED: 'error',
};

export const NOTIFICATION_STATUS_TONES: Record<NotificationStatus, BadgeVariant> = {
  PENDING: 'warning',
  SENT: 'success',
  FAILED: 'error',
};

export const ORDER_TRANSITIONS: Record<
  OrderStatus,
  Array<{ to: OrderStatus; actors: CommercialParty[] }>
> = {
  DRAFT: [
    { to: 'OFFERED', actors: ['buyer'] },
    { to: 'CANCELLED', actors: ['buyer'] },
  ],
  OFFERED: [
    { to: 'ACCEPTED', actors: ['buyer'] },
    { to: 'CANCELLED', actors: ['buyer'] },
  ],
  ACCEPTED: [
    { to: 'SCHEDULED', actors: ['buyer', 'seller'] },
    { to: 'CANCELLED', actors: ['buyer', 'seller'] },
    { to: 'DISPUTED', actors: ['buyer', 'seller'] },
  ],
  SCHEDULED: [
    { to: 'IN_TRANSIT', actors: ['seller'] },
    { to: 'CANCELLED', actors: ['buyer', 'seller'] },
    { to: 'DISPUTED', actors: ['buyer', 'seller'] },
  ],
  IN_TRANSIT: [
    { to: 'DELIVERED', actors: ['seller'] },
    { to: 'DISPUTED', actors: ['buyer', 'seller'] },
  ],
  DELIVERED: [
    { to: 'RECEIVED', actors: ['buyer'] },
    { to: 'DISPUTED', actors: ['buyer', 'seller'] },
  ],
  RECEIVED: [
    { to: 'CLOSED', actors: ['buyer', 'seller'] },
    { to: 'DISPUTED', actors: ['buyer', 'seller'] },
  ],
  DISPUTED: [{ to: 'CLOSED', actors: ['buyer', 'seller'] }],
  CLOSED: [],
  CANCELLED: [],
};

export function availableOrderTransitions(
  status: OrderStatus,
  party: CommercialParty,
): OrderStatus[] {
  return ORDER_TRANSITIONS[status]
    .filter((transition) => transition.actors.includes(party))
    .map((transition) => transition.to);
}

/** Computes the backend-validated offer total from its price components. */
export function offerTotal(
  components: {
    material_price: string | number;
    freight?: string | number;
    handling?: string | number;
    taxes?: string | number;
    supplier_contribution?: string | number;
  },
): string {
  const value =
    Number(components.material_price || 0) +
    Number(components.freight || 0) +
    Number(components.handling || 0) +
    Number(components.taxes || 0) -
    Number(components.supplier_contribution || 0);
  return value.toFixed(2);
}

export function formatMoney(amount: string | number | null | undefined, currency = 'INR'): string {
  if (amount === null || amount === undefined || amount === '') {
    return '—';
  }
  const numeric = Number(amount);
  if (!Number.isFinite(numeric)) {
    return String(amount);
  }
  return `${numeric.toLocaleString('en-IN', { minimumFractionDigits: 2, maximumFractionDigits: 2 })} ${currency}`;
}
