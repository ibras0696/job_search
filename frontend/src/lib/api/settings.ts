import { client } from './core/client';
import type { ApiResponse } from './core/types';
import type { RawUser } from '@/lib/api/auth';

// Settings API wired to live backend contract per API_CONTRACT.md.
// GET    /api/v1/users/me               -> RawUser (snake_case: display_name)
// PATCH  /api/v1/users/me               -> RawUser
// POST   /api/v1/auth/change-password   -> {changed: true}
// DELETE /api/v1/users/me              -> {deleted: true}

export interface UpdateProfilePayload {
  display_name?: string;
}

export interface ChangePasswordPayload {
  current_password: string;
  new_password: string;
}

export const settingsApi = {
  getMe: () => client.get<ApiResponse<RawUser>>('/users/me'),
  updateMe: (data: UpdateProfilePayload) =>
    client.patch<ApiResponse<RawUser>>('/users/me', data),
  changePassword: (data: ChangePasswordPayload) =>
    client.post<ApiResponse<{ changed: boolean }>>('/auth/change-password', data),
  deleteMe: () =>
    client.delete<ApiResponse<{ deleted: boolean }>>('/users/me'),
};
