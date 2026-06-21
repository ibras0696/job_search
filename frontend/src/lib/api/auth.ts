import type { AuthUser, UserRole, UserStatus } from '@/contexts/AuthContext';
import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Auth API — typed against the live backend contract (snake_case, ApiResponse envelope).

export interface LoginPayload {
  email: string;
  password: string;
  remember: boolean;
}

export interface RegisterPayload {
  email: string;
  password: string;
  consentVersion: string;
}

// Raw user as the backend serialises it (src/modules/auth + users).
export interface RawUser {
  id: string;
  email: string;
  role: UserRole;
  status: UserStatus;
  display_name: string | null;
}

// POST /auth/login wraps the user alongside the issued token; the access token
// itself lives in an HttpOnly cookie, so the SPA only needs `user`.
export interface LoginResult {
  access_token: string;
  token_type: string;
  user: RawUser;
}

export function mapUser(raw: RawUser): AuthUser {
  return {
    id: raw.id,
    email: raw.email,
    role: raw.role,
    status: raw.status,
    displayName: raw.display_name,
  };
}

export const authApi = {
  me: () => client.get<ApiResponse<RawUser>>('/auth/me'),
  login: (payload: LoginPayload) => client.post<ApiResponse<LoginResult>>('/auth/login', payload),
  register: (payload: RegisterPayload) =>
    client.post<ApiResponse<RawUser | null>>('/auth/register', {
      email: payload.email,
      password: payload.password,
      consent_version: payload.consentVersion,
    }),
  logout: () => client.post<ApiResponse<null>>('/auth/logout'),
};
