import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Superadmin API - wired to live endpoints per API_CONTRACT.md:
// GET  /superadmin/overview
// GET  /superadmin/users
// POST /superadmin/users/{id}/approve
// POST /superadmin/users/{id}/block
// POST /superadmin/users/{id}/unblock
// GET  /superadmin/analytics/by-platform
// GET  /superadmin/ai-analytics/overview
// GET  /superadmin/ai-analytics/by-user
// GET  /superadmin/ai-analytics/events
// GET  /superadmin/users/{id}/analytics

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

export interface AdminPlatformStat {
  source: string;
  total: number;
  replies: number;
  reply_rate: number;
}

export interface AdminByPlatformData {
  platforms: AdminPlatformStat[];
}

export interface AiUsageOverview {
  total_calls: number;
  ok_calls: number;
  failed_calls: number;
  input_chars: number;
  output_chars: number;
  tokens_in: number;
  tokens_out: number;
  platform_key_calls: number;
  by_task: Record<string, number>;
  by_provider: Record<string, number>;
}

export interface AiUserUsage {
  user_id: string | null;
  email: string | null;
  calls: number;
  input_chars: number;
  output_chars: number;
  tokens_in: number;
  tokens_out: number;
  last_used_at: string | null;
}

export interface AiUsageEvent {
  id: string;
  user_id: string | null;
  email: string | null;
  task: string;
  provider: string;
  model: string;
  input_chars: number;
  output_chars: number;
  tokens_in: number | null;
  tokens_out: number | null;
  latency_ms: number;
  ok: boolean;
  error_code: string | null;
  used_platform_key: boolean;
  created_at: string;
}

export interface AiLimitSettings {
  enabled: boolean;
  daily_calls_per_user: number;
  daily_input_chars_per_user: number;
  daily_output_chars_per_user: number;
}

export type AiLimitSettingsPatch = Partial<AiLimitSettings>;

export interface AdminUserAnalytics {
  sent_total: number;
  reply_rate: number;
  by_stage: Record<string, number>;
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

  analyticsByPlatform: () =>
    client.get<ApiResponse<AdminByPlatformData>>('/superadmin/analytics/by-platform'),

  aiAnalyticsOverview: () =>
    client.get<ApiResponse<AiUsageOverview>>('/superadmin/ai-analytics/overview'),

  aiAnalyticsByUser: (params?: { limit?: number }) =>
    client.get<ApiResponse<AiUserUsage[]>>('/superadmin/ai-analytics/by-user', { params }),

  aiAnalyticsEvents: (params?: { limit?: number }) =>
    client.get<ApiResponse<AiUsageEvent[]>>('/superadmin/ai-analytics/events', { params }),

  aiLimits: () =>
    client.get<ApiResponse<AiLimitSettings>>('/superadmin/ai-limits'),

  updateAiLimits: (payload: AiLimitSettingsPatch) =>
    client.patch<ApiResponse<AiLimitSettings>>('/superadmin/ai-limits', payload),

  userAnalytics: (userId: string) =>
    client.get<ApiResponse<AdminUserAnalytics>>(`/superadmin/users/${userId}/analytics`),
};
