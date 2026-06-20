import { client } from './core/client';
import type { ApiResponse } from './core/types';
import type { AuthUser } from '@/contexts/AuthContext';

// Settings API wired to:
// GET   /api/v1/users/me           - fetch current user profile
// PATCH /api/v1/users/me           - update profile fields (display_name)

export interface UpdateProfilePayload {
  display_name?: string;
}

export const settingsApi = {
  getMe: () => client.get<ApiResponse<AuthUser>>('/users/me'),

  updateMe: (data: UpdateProfilePayload) =>
    client.patch<ApiResponse<AuthUser>>('/users/me', data),
};
