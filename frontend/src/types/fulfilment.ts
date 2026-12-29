/**
 * Phase 6: Fulfilment types (Modules A–I).
 *
 * TypeScript definitions mirroring the backend fulfilment schemas. Public/restricted
 * variants encode role-based access: transporter/customer contact and assignment
 * details are restricted to the owning organisation and platform admins.
 */

export type OrderStatus = 'DRAFT' | 'ACCEPTED' | 'SCHEDULED' | 'IN_TRANSIT' | 'DELIVERED' | 'RECEIVED' | 'CLOSED' | 'CANCELLED' | 'DISPUTED';

export type TransporterStatus = 'PENDING' | 'VERIFIED' | 'SUSPENDED' | 'REVOKED';
export type VehicleType = 'RIGID' | 'ARTICULATED' | 'TANKER' | 'FLATBED' | 'CONTAINER' | 'OTHER';
export type VehicleStatus = 'ACTIVE' | 'MAINTENANCE' | 'RETIRED';
export type ShipmentStatus = 'DRAFT' | 'SCHEDULED' | 'DISPATCHED' | 'IN_TRANSIT' | 'DELIVERED' | 'PARTIALLY_DELIVERED' | 'CANCELLED' | 'EXCEPTION';
export type LoadStatus = 'DRAFT' | 'DISPATCHED' | 'IN_TRANSIT' | 'DELIVERED' | 'RECEIVED' | 'REJECTED' | 'EXCEPTION';
export type CustodyEventType =
  | 'ORDER_CREATED'
  | 'ORDER_ACCEPTED'
  | 'SHIPMENT_CREATED'
  | 'SHIPMENT_SCHEDULED'
  | 'SHIPMENT_DISPATCHED'
  | 'SHIPMENT_IN_TRANSIT'
  | 'SHIPMENT_DELIVERED'
  | 'SHIPMENT_CANCELLED'
  | 'LOAD_DISPATCHED'
  | 'LOAD_IN_TRANSIT'
  | 'LOAD_DELIVERED'
  | 'LOAD_RECEIVED'
  | 'CUSTODY_TRANSFER'
  | 'DISCREPANCY_REPORTED';
export type ReceiptStatus = 'CONFIRMED' | 'PARTIAL_ACCEPT' | 'REJECTED' | 'DISPUTED';
export type DisputeCategory =
  | 'WEIGHT_DISCREPANCY'
  | 'QUALITY_DISCREPANCY'
  | 'DAMAGE'
  | 'LATE_DELIVERY'
  | 'MISSING_DOCUMENT'
  | 'OTHER';
export type DisputeStatus = 'OPEN' | 'IN_REVIEW' | 'RESOLVED' | 'REJECTED' | 'CLOSED';
export type ImpactType =
  | 'ACTUAL_ACCEPTED_QTY'
  | 'ESTIMATED_DIVERSION'
  | 'MODELLED_EMISSIONS_IMPACT'
  | 'VERIFIED_EMISSIONS_REDUCTION';
export type QuantityUnit = 'TONNE' | 'KG' | 'CUBIC_METER' | 'LITRE' | 'BAG' | 'OTHER';

export const SHIPMENT_STATUSES: readonly ShipmentStatus[] = [
  'DRAFT',
  'SCHEDULED',
  'DISPATCHED',
  'IN_TRANSIT',
  'DELIVERED',
  'PARTIALLY_DELIVERED',
  'CANCELLED',
  'EXCEPTION',
];

export const DISPUTE_CATEGORIES: readonly DisputeCategory[] = [
  'WEIGHT_DISCREPANCY',
  'QUALITY_DISCREPANCY',
  'DAMAGE',
  'LATE_DELIVERY',
  'MISSING_DOCUMENT',
  'OTHER',
];

export interface Order {
  id: string;
  buyer_organisation_id: string;
  seller_organisation_id: string;
  supply_listing_id: string;
  quantity: string;
  quantity_unit: string;
  status: OrderStatus;
  accepted_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface OrderCreateInput {
  supply_listing_id: string;
  seller_organisation_id?: string;
  quantity: string;
  quantity_unit: string;
  currency?: string;
  delivery_terms: string;
  requested_delivery_date: string;
}

export interface OrderAcceptInput {
  seller_notes?: string;
}

export interface TransporterPublic {
  id: string;
  organisation_id: string;
  status: TransporterStatus;
  verification_status: string;
  operating_radius_km: number | null;
  preferred_vehicle_types: string[];
  is_active: boolean;
  created_at: string;
  contact_name?: string | null;
  contact_email?: string | null;
  contact_phone?: string | null;
  contact_address?: string | null;
}

export interface TransporterRestricted extends TransporterPublic {
  contact_name: string | null;
  contact_email: string | null;
  contact_phone: string | null;
  contact_address: string | null;
  updated_at: string;
}

export interface TransporterCreateInput {
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  contact_address?: string;
  operating_radius_km?: number;
  preferred_vehicle_types?: string[];
}

export interface TransporterUpdateInput {
  contact_name?: string;
  contact_email?: string;
  contact_phone?: string;
  contact_address?: string;
  operating_radius_km?: number;
  preferred_vehicle_types?: string[];
  is_active?: boolean;
}

export interface TransporterPermit {
  id: string;
  transporter_id: string;
  permit_type: string;
  permit_reference: string;
  issuing_authority: string;
  issue_date: string;
  expiry_date: string;
  supporting_document_id: string | null;
  review_status: string;
  is_expired: boolean;
  created_at: string;
  updated_at: string;
}

export interface TransporterPermitCreateInput {
  permit_type: string;
  permit_reference: string;
  issuing_authority: string;
  issue_date: string;
  expiry_date: string;
  supporting_document_id?: string;
}

export interface ServiceArea {
  id: string;
  transporter_id: string;
  name: string;
  countries: string[] | null;
  states: string[] | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface ServiceAreaCreateInput {
  name: string;
  countries?: string[];
  states?: string[];
  is_active?: boolean;
}

export interface Vehicle {
  id: string;
  transporter_id: string;
  vehicle_identifier: string;
  vehicle_type: VehicleType;
  capacity_weight_tonnes: number;
  capacity_volume_cubic_meters: number;
  status: VehicleStatus;
  driver_name: string | null;
  driver_licence: string | null;
  created_at: string;
  updated_at: string;
}

export interface VehicleCreateInput {
  vehicle_identifier: string;
  vehicle_type: VehicleType;
  capacity_weight_tonnes?: number;
  capacity_volume_cubic_meters?: number;
  driver_name?: string;
  driver_licence?: string;
}

export interface VehicleUpdateInput {
  vehicle_identifier?: string;
  vehicle_type?: VehicleType;
  capacity_weight_tonnes?: number;
  capacity_volume_cubic_meters?: number;
  status?: VehicleStatus;
  driver_name?: string;
  driver_licence?: string;
}

export interface RateCard {
  id: string;
  transporter_id: string;
  name: string;
  origin_zone: string | null;
  destination_zone: string | null;
  rate_per_tonne_km: number;
  minimum_charge: number;
  currency: string;
  effective_from: string;
  effective_to: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface RateCardCreateInput {
  name: string;
  origin_zone?: string;
  destination_zone?: string;
  rate_per_tonne_km?: number;
  minimum_charge?: number;
  currency?: string;
  effective_from: string;
  effective_to?: string;
}

export interface RateCardUpdateInput {
  name?: string;
  origin_zone?: string;
  destination_zone?: string;
  rate_per_tonne_km?: number;
  minimum_charge?: number;
  currency?: string;
  effective_from?: string;
  effective_to?: string;
  is_active?: boolean;
}

export interface ShipmentPublic {
  id: string;
  order_id: string;
  transporter_id: string;
  pickup_facility_id: string;
  delivery_facility_id: string;
  status: ShipmentStatus;
  planned_dispatch_at: string | null;
  planned_delivery_at: string | null;
  dispatched_at: string | null;
  delivered_at: string | null;
  total_expected_quantity: string;
  quantity_unit: string;
  created_at: string;
}

export interface ShipmentRestricted extends ShipmentPublic {
  pickup_location_reference: string | null;
  delivery_location_reference: string | null;
  transport_documents: Array<{ id?: string; name?: string; reference?: string }>;
  cancellation_reason: string | null;
  cancelled_at: string | null;
}

export interface ShipmentCreateInput {
  order_id: string;
  transporter_id: string;
  pickup_facility_id: string;
  delivery_facility_id: string;
  pickup_location_reference?: string;
  delivery_location_reference?: string;
  planned_dispatch_at?: string;
  planned_delivery_at?: string;
  total_expected_quantity: string;
  quantity_unit: string;
  transport_documents?: Array<{ id?: string; name?: string; reference?: string }>;
}

export interface ShipmentScheduleInput {
  planned_dispatch_at: string;
  planned_delivery_at?: string;
}

export interface ShipmentDispatchInput {
  dispatched_at?: string;
}

export interface ShipmentCancelInput {
  cancellation_reason: string;
}

export interface Load {
  id: string;
  shipment_id: string;
  vehicle_id: string;
  load_identifier: string;
  driver_reference: string | null;
  dispatched_at: string | null;
  delivered_at: string | null;
  dispatch_weight: string | null;
  received_weight: string | null;
  quantity_unit: string;
  weighbridge_document_id: string | null;
  proof_of_delivery_id: string | null;
  status: LoadStatus;
  notes: string | null;
  weight_difference: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoadCreateInput {
  shipment_id?: string;
  vehicle_id: string;
  load_identifier: string;
  driver_reference: string;
  quantity_unit: string;
}

export interface LoadDispatchInput {
  dispatched_at?: string;
  dispatch_weight: string;
}

export interface LoadDeliverInput {
  delivered_at?: string;
  received_weight: string;
  proof_of_delivery_id?: string;
}

export interface CustodyEvent {
  id: string;
  order_id: string | null;
  shipment_id: string | null;
  load_id: string | null;
  event_type: CustodyEventType;
  actor_organisation_id: string;
  actor_user_id: string | null;
  facility_id: string | null;
  occurred_at: string;
  location_reference: string | null;
  document_reference: string | null;
  previous_event_hash: string;
  current_event_hash: string;
  event_metadata: Record<string, unknown>;
  created_at: string;
}

export interface CustodyEventCreateInput {
  order_id?: string;
  shipment_id?: string;
  load_id?: string;
  event_type: string;
  actor_organisation_id: string;
  actor_user_id?: string;
  facility_id?: string;
  occurred_at: string;
  location_reference?: string;
  document_reference?: string;
  event_metadata?: Record<string, unknown>;
}

export interface BuyerReceipt {
  id: string;
  shipment_id: string;
  load_id: string | null;
  buyer_organisation_id: string;
  receipt_status: ReceiptStatus;
  received_quantity: string;
  dispatch_weight: string;
  weight_difference: string;
  tolerance_percent: string;
  within_tolerance: boolean;
  rejection_reason: string | null;
  evidence_ids: string[];
  dispute_id: string | null;
  order_kept_open: boolean;
  confirmed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface BuyerReceiptCreateInput {
  shipment_id: string;
  load_id?: string;
  receipt_status: ReceiptStatus;
  received_quantity: string;
  dispatch_weight: string;
  tolerance_percent?: string;
  rejection_reason?: string;
  evidence_ids?: string[];
  order_kept_open?: boolean;
}

export interface Dispute {
  id: string;
  order_id: string | null;
  shipment_id: string | null;
  load_id: string | null;
  buyer_organisation_id: string;
  transporter_organisation_id: string;
  category: DisputeCategory;
  status: DisputeStatus;
  title: string;
  description: string | null;
  supporting_evidence_ids: string[];
  responsible_parties: Array<{ organisation_id: string; role: string }>;
  resolution: string | null;
  resolution_notes: string | null;
  resolved_by_user_id: string | null;
  resolved_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface DisputeCreateInput {
  order_id?: string;
  shipment_id?: string;
  load_id?: string;
  buyer_organisation_id: string;
  transporter_organisation_id: string;
  category: DisputeCategory;
  title: string;
  description?: string;
  supporting_evidence_ids?: string[];
  responsible_parties?: Array<{ organisation_id: string; role: string }>;
}

export interface DisputeResolveInput {
  resolution: string;
  resolution_notes?: string;
}

export interface EnvironmentalImpact {
  id: string;
  shipment_id: string | null;
  load_id: string | null;
  accepted_quantity: string;
  estimated_diversion: string;
  modelled_emissions_impact: string | null;
  verified_emissions_reduction: string | null;
  methodology_id: string | null;
  methodology_version: string | null;
  methodology_validated: boolean;
  baseline_reference: string | null;
  unit: string;
  created_at: string;
  updated_at: string;
}

export interface EnvironmentalImpactCreateInput {
  shipment_id?: string;
  load_id?: string;
  accepted_quantity: string;
  estimated_diversion?: string;
  modelled_emissions_impact?: string;
  verified_emissions_reduction?: string;
  methodology_id?: string;
  methodology_version?: string;
  methodology_validated?: boolean;
  baseline_reference?: string;
  unit?: string;
}

export interface FulfilmentListParams {
  page?: number;
  page_size?: number;
  status?: string;
  organisation_id?: string;
}

export interface FulfilmentListResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export const SHIPMENT_STATUS_LABELS: Record<ShipmentStatus, string> = {
  DRAFT: 'Draft',
  SCHEDULED: 'Scheduled',
  DISPATCHED: 'Dispatched',
  IN_TRANSIT: 'In Transit',
  DELIVERED: 'Delivered',
  PARTIALLY_DELIVERED: 'Partially Delivered',
  CANCELLED: 'Cancelled',
  EXCEPTION: 'Exception',
};

export const LOAD_STATUS_LABELS: Record<LoadStatus, string> = {
  DRAFT: 'Draft',
  DISPATCHED: 'Dispatched',
  IN_TRANSIT: 'In Transit',
  DELIVERED: 'Delivered',
  RECEIVED: 'Received',
  REJECTED: 'Rejected',
  EXCEPTION: 'Exception',
};

export const RECEIPT_STATUS_LABELS: Record<ReceiptStatus, string> = {
  CONFIRMED: 'Confirmed',
  PARTIAL_ACCEPT: 'Partial Accept',
  REJECTED: 'Rejected',
  DISPUTED: 'Disputed',
};

export const DISPUTE_STATUS_LABELS: Record<DisputeStatus, string> = {
  OPEN: 'Open',
  IN_REVIEW: 'In Review',
  RESOLVED: 'Resolved',
  REJECTED: 'Rejected',
  CLOSED: 'Closed',
};

export const TRANSPORTER_STATUS_LABELS: Record<TransporterStatus, string> = {
  PENDING: 'Pending',
  VERIFIED: 'Verified',
  SUSPENDED: 'Suspended',
  REVOKED: 'Revoked',
};
