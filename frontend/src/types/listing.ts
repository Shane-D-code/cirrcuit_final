export type ListingStatus =
  | 'DRAFT'
  | 'PENDING_REVIEW'
  | 'PUBLISHED'
  | 'PAUSED'
  | 'CLOSED'
  | 'EXPIRED'
  | 'REJECTED';

export type PricingType = 'FIXED' | 'NEGOTIABLE' | 'AUCTION' | 'POA';

export type QuantityUnit = 'TONNE' | 'KG' | 'CUBIC_METER' | 'LITRE' | 'BAG' | 'OTHER';

export type SupplyFrequency = 'ONE_OFF' | 'DAILY' | 'WEEKLY' | 'MONTHLY' | 'QUARTERLY' | 'OTHER';

export type PhysicalForm = 'POWDER' | 'GRANULAR' | 'SLURRY' | 'LIQUID' | 'BULK' | 'BAGGED' | 'OTHER';

export type ListingType = 'SUPPLY' | 'DEMAND';

// ---------------------------------------------------------------------------
// Public listing views (cross-organisation, no restricted data)
// ---------------------------------------------------------------------------

export interface SupplyListingPublic {
  id: string;
  material_concept_id: string;
  material_profile_id: string;
  available_quantity: string;
  quantity_unit: QuantityUnit;
  minimum_order_quantity: string | null;
  supply_frequency: SupplyFrequency;
  physical_form: PhysicalForm;
  packaging: string | null;
  availability_date: string;
  expected_recurring_availability: boolean;
  location: string; // Generalised location only
  pricing_type: PricingType;
  asking_price: string | null;
  currency: string;
  listing_description: string | null;
  status: ListingStatus;
  expiry_date: string | null;
  created_at: string;
  updated_at: string;
}

export interface DemandListingPublic {
  id: string;
  material_concept_id: string;
  required_quantity: string;
  minimum_quantity: string | null;
  maximum_quantity: string | null;
  quantity_unit: QuantityUnit;
  required_material_properties: Array<{
    property_code: string;
    min_value: string | null;
    max_value: string | null;
    unit: string | null;
    is_mandatory: boolean;
  }> | null;
  delivery_location: string; // Generalised delivery location
  target_delivery_date: string;
  delivery_frequency: SupplyFrequency;
  target_price: string | null;
  currency: string;
  listing_description: string | null;
  status: ListingStatus;
  expiry_date: string | null;
  created_at: string;
  updated_at: string;
}

// ---------------------------------------------------------------------------
// Restricted listing views (owning organisation only)
// ---------------------------------------------------------------------------

export interface SupplyListingRestricted extends SupplyListingPublic {
  organisation_id: string;
  facility_id: string; // Exact facility identity
  suitability_assessment_id: string | null;
  supporting_evidence: Record<string, unknown> | null;
  published_at: string | null;
  paused_at: string | null;
  closed_at: string | null;
  rejected_at: string | null;
  rejection_reason: string | null;
  // Module H: allocation / auction references (commercially sensitive)
  auction_reference: string | null;
  allocation_reference: string | null;
  allocation_authority: string | null;
  allocation_date: string | null;
  allocation_quantity: string | null;
  allocation_outcome: string | null;
  allocation_documentation: Record<string, unknown> | null;
}

export interface DemandListingRestricted extends DemandListingPublic {
  organisation_id: string;
  intended_application_id: string | null;
  required_permits_or_compliance: Array<string> | null;
  supporting_specifications: Record<string, unknown> | null;
  published_at: string | null;
  paused_at: string | null;
  closed_at: string | null;
  rejected_at: string | null;
  rejection_reason: string | null;
}

// ---------------------------------------------------------------------------
// Create / update inputs
// ---------------------------------------------------------------------------

export interface SupplyListingCreateInput {
  facility_id: string;
  material_profile_id: string;
  material_concept_id: string;
  suitability_assessment_id?: string | null;
  available_quantity: string;
  quantity_unit: QuantityUnit;
  minimum_order_quantity?: string | null;
  supply_frequency: SupplyFrequency;
  physical_form: PhysicalForm;
  packaging?: string | null;
  availability_date: string;
  expected_recurring_availability: boolean;
  location: string;
  pricing_type: PricingType;
  asking_price?: string | null;
  currency: string;
  listing_description?: string | null;
  supporting_evidence?: Array<string> | null;
  expiry_date?: string | null;
  auction_reference?: string | null;
  allocation_reference?: string | null;
  allocation_authority?: string | null;
  allocation_date?: string | null;
  allocation_quantity?: string | null;
  allocation_outcome?: string | null;
  allocation_documentation?: Record<string, unknown> | null;
}

export interface SupplyListingUpdateInput {
  facility_id?: string;
  material_profile_id?: string;
  material_concept_id?: string;
  suitability_assessment_id?: string | null;
  available_quantity?: string;
  quantity_unit?: QuantityUnit;
  minimum_order_quantity?: string | null;
  supply_frequency?: SupplyFrequency;
  physical_form?: PhysicalForm;
  packaging?: string | null;
  availability_date?: string;
  expected_recurring_availability?: boolean;
  location?: string;
  pricing_type?: PricingType;
  asking_price?: string | null;
  currency?: string;
  listing_description?: string | null;
  supporting_evidence?: Array<string> | null;
  expiry_date?: string | null;
  auction_reference?: string | null;
  allocation_reference?: string | null;
  allocation_authority?: string | null;
  allocation_date?: string | null;
  allocation_quantity?: string | null;
  allocation_outcome?: string | null;
  allocation_documentation?: Record<string, unknown> | null;
}

export interface DemandListingCreateInput {
  intended_application_id?: string | null;
  material_concept_id: string;
  required_quantity: string;
  minimum_quantity?: string | null;
  maximum_quantity?: string | null;
  quantity_unit: QuantityUnit;
  required_material_properties?: Array<{
    property_code: string;
    min_value?: string | null;
    max_value?: string | null;
    unit?: string | null;
    is_mandatory?: boolean;
  }> | null;
  delivery_location: string;
  target_delivery_date: string;
  delivery_frequency: SupplyFrequency;
  target_price?: string | null;
  currency: string;
  required_permits_or_compliance?: Array<string> | null;
  supporting_specifications?: Record<string, unknown> | null;
  listing_description?: string | null;
  expiry_date?: string | null;
}

export interface DemandListingUpdateInput {
  intended_application_id?: string | null;
  material_concept_id?: string;
  required_quantity?: string;
  minimum_quantity?: string | null;
  maximum_quantity?: string | null;
  quantity_unit?: QuantityUnit;
  required_material_properties?: Array<{
    property_code: string;
    min_value?: string | null;
    max_value?: string | null;
    unit?: string | null;
    is_mandatory?: boolean;
  }> | null;
  delivery_location?: string;
  target_delivery_date?: string;
  delivery_frequency?: SupplyFrequency;
  target_price?: string | null;
  currency?: string;
  required_permits_or_compliance?: Array<string> | null;
  supporting_specifications?: Record<string, unknown> | null;
  listing_description?: string | null;
  expiry_date?: string | null;
}

// ---------------------------------------------------------------------------
// Listing list response
// ---------------------------------------------------------------------------

export interface ListingListResponse<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

// ---------------------------------------------------------------------------
// Listing action inputs
// ---------------------------------------------------------------------------

export interface ListingPauseInput {
  reason?: string | null;
}

export interface ListingCloseInput {
  reason?: string | null;
}

export interface ListingRejectInput {
  rejection_reason: string;
}

// ---------------------------------------------------------------------------
// Listing list filter params
// ---------------------------------------------------------------------------

export interface ListingListParams {
  material_concept_id?: string;
  location?: string;
  status?: ListingStatus;
  availability_date_from?: string;
  availability_date_to?: string;
  organisation_type?: string;
  min_quantity?: string;
  max_quantity?: string;
  quantity_unit?: QuantityUnit;
  page?: number;
  page_size?: number;
}

// ---------------------------------------------------------------------------
// Listing status labels
// ---------------------------------------------------------------------------

export const LISTING_STATUS_LABELS: Record<ListingStatus, string> = {
  DRAFT: 'Draft',
  PENDING_REVIEW: 'Pending Review',
  PUBLISHED: 'Published',
  PAUSED: 'Paused',
  CLOSED: 'Closed',
  EXPIRED: 'Expired',
  REJECTED: 'Rejected',
};

export const LISTING_STATUS_TONES: Record<ListingStatus, 'neutral' | 'emerald' | 'danger' | 'amber'> = {
  DRAFT: 'neutral',
  PENDING_REVIEW: 'amber',
  PUBLISHED: 'emerald',
  PAUSED: 'amber',
  CLOSED: 'danger',
  EXPIRED: 'danger',
  REJECTED: 'danger',
};
