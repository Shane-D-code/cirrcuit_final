export type UserRole = 'ADMIN' | 'ANALYST' | 'OPERATOR' | 'VIEWER';

export interface User {
  id: string;
  organisation_id: string;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  is_verified: boolean;
  created_at: string;
  updated_at: string;
  last_login_at: string | null;
}

export interface UserUpdatePayload {
  full_name: string;
}
