import type { AuthSession, Organisation, User } from '@/types';

export const TEST_USER: User = {
  id: '11111111-1111-4111-8111-111111111111',
  organisation_id: '22222222-2222-4222-8222-222222222222',
  email: 'ada@example.com',
  full_name: 'Ada Lovelace',
  role: 'ADMIN',
  is_active: true,
  is_verified: false,
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-20T10:00:00Z',
  last_login_at: '2026-12-21T09:00:00Z',
};

export const TEST_SESSION: AuthSession = {
  access_token: 'test-access-token',
  token_type: 'bearer',
  expires_in: 900,
  user: TEST_USER,
};

export const TEST_ORGANISATION: Organisation = {
  id: TEST_USER.organisation_id,
  name: 'Northwind Circular',
  slug: 'northwind-circular',
  description: 'Industrial by-product exchange in the Humber cluster.',
  industry_type: 'Manufacturing',
  country: 'GB',
  is_active: true,
  created_at: '2026-12-20T10:00:00Z',
  updated_at: '2026-12-20T10:00:00Z',
};
