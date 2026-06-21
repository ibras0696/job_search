import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Superadmin API - wired to live endpoints per API_CONTRACT.md:
// GET  /superadmin/overview
// GET  /superadmin/users
// POST /superadmin/users/{id}/approve
// POST /superadmin/users/{id}/block
// POST /superadmin/users/{id}/unblock

export interface SuperadminOverview {
  total_users: number;
  pending_users: number;
  active_users: number;
  blocked_users: number;
  total_applications: number;
}

export interface SuperadminUser {
  id: string;
  email: string;
  role: string;
  status: 'pending' | 'active' | 'blocked';
  display_name: string | null;
  last_login_at: string | null;
  created_at: string;
}

export interface SuperadminUsersPage {
  items: SuperadminUser[];
  total: number;
  limit: number;
  offset: number;
}

export const superadminApi = {
  overview: () =>
    client.get<ApiResponse<SuperadminOverview>>('/superadmin/overview'),

  listUsers: (params?: { limit?: number; offset?: number }) =>
    client.get<ApiResponse<SuperadminUsersPage>>('/superadmin/users', { params }),

  approveUser: (id: string) =>
    client.post<ApiResponse<SuperadminUser>>(`/superadmin/users/${id}/approve`),

  blockUser: (id: string, reason?: string) =>
    client.post<ApiResponse<SuperadminUser>>(`/superadmin/users/${id}/block`, { reason }),

  unblockUser: (id: string) =>
    client.post<ApiResponse<SuperadminUser>>(`/superadmin/users/${id}/unblock`),
};
