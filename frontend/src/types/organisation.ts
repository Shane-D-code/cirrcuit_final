export interface Organisation {
  id: string;
  name: string;
  slug: string;
  description: string | null;
  industry_type: string | null;
  country: string | null;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface OrganisationUpdatePayload {
  name?: string;
  description?: string | null;
  industry_type?: string | null;
  country?: string | null;
}
