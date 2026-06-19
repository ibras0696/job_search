import type { AuthUser } from '@/contexts/AuthContext';
import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Auth API stubs — typed against the backend contract (docs/api/auth.md).
// Implemented in Sprint 1.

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

export const authApi = {
  me: () => client.get<ApiResponse<AuthUser>>('/auth/me'),
  login: (payload: LoginPayload) => client.post<ApiResponse<AuthUser>>('/auth/login', payload),
  register: (payload: RegisterPayload) => client.post<ApiResponse<null>>('/auth/register', payload),
  logout: () => client.post<ApiResponse<null>>('/auth/logout'),
};
