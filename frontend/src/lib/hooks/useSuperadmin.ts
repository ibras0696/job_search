import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { superadminApi } from '@/lib/api/superadmin';
import { client } from '@/lib/api/core/client';
import type { ApiResponse } from '@/lib/api/core/types';

// ─── Overview ────────────────────────────────────────────────────────────────

export function useSuperadminOverview() {
  return useQuery({
    queryKey: ['superadmin', 'overview'],
    queryFn: () => superadminApi.overview().then((r) => r.data),
    staleTime: 60_000,
  });
}

// ─── Users list ───────────────────────────────────────────────────────────────

export function useSuperadminUsers(params?: { limit?: number; offset?: number }) {
  return useQuery({
    queryKey: ['superadmin', 'users', params],
    queryFn: () => superadminApi.listUsers(params).then((r) => r.data),
    staleTime: 30_000,
  });
}

// ─── Approve user ─────────────────────────────────────────────────────────────

export function useApproveUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => superadminApi.approveUser(id).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['superadmin', 'users'] });
      void qc.invalidateQueries({ queryKey: ['superadmin', 'overview'] });
    },
  });
}

// ─── Block user ───────────────────────────────────────────────────────────────

export function useBlockUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, reason }: { id: string; reason?: string }) =>
      superadminApi.blockUser(id, reason).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['superadmin', 'users'] });
      void qc.invalidateQueries({ queryKey: ['superadmin', 'overview'] });
    },
  });
}

// ─── Unblock user ─────────────────────────────────────────────────────────────

export function useUnblockUser() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (id: string) => superadminApi.unblockUser(id).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['superadmin', 'users'] });
      void qc.invalidateQueries({ queryKey: ['superadmin', 'overview'] });
    },
  });
}

// ─── Platform analytics ───────────────────────────────────────────────────────

export function useAdminAnalyticsByPlatform() {
  return useQuery({
    queryKey: ['superadmin', 'analytics', 'by-platform'],
    queryFn: () => superadminApi.analyticsByPlatform().then((r) => r.data),
    staleTime: 60_000,
  });
}

// ─── AI analytics ────────────────────────────────────────────────────────────

export function useAdminAiOverview() {
  return useQuery({
    queryKey: ['superadmin', 'ai-analytics', 'overview'],
    queryFn: () => superadminApi.aiAnalyticsOverview().then((r) => r.data),
    staleTime: 30_000,
  });
}

export function useAdminAiByUser(limit = 20) {
  return useQuery({
    queryKey: ['superadmin', 'ai-analytics', 'by-user', limit],
    queryFn: () => superadminApi.aiAnalyticsByUser({ limit }).then((r) => r.data),
    staleTime: 30_000,
  });
}

export function useAdminAiEvents(limit = 50) {
  return useQuery({
    queryKey: ['superadmin', 'ai-analytics', 'events', limit],
    queryFn: () => superadminApi.aiAnalyticsEvents({ limit }).then((r) => r.data),
    staleTime: 30_000,
  });
}

export function useAdminAiLimits() {
  return useQuery({
    queryKey: ['superadmin', 'ai-limits'],
    queryFn: () => superadminApi.aiLimits().then((r) => r.data),
    staleTime: 30_000,
  });
}

export function useUpdateAdminAiLimits() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (payload: Parameters<typeof superadminApi.updateAiLimits>[0]) =>
      superadminApi.updateAiLimits(payload).then((r) => r.data),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['superadmin', 'ai-limits'] });
    },
  });
}

// ─── Per-user analytics ───────────────────────────────────────────────────────

export function useAdminUserAnalytics(userId: string) {
  return useQuery({
    queryKey: ['superadmin', 'users', userId, 'analytics'],
    queryFn: () => superadminApi.userAnalytics(userId).then((r) => r.data),
    staleTime: 60_000,
    enabled: !!userId,
  });
}

// ─── Audit log (GET /compliance/audit) ───────────────────────────────────────
// Using direct client call here (not via compliance.ts which has wrong types for
// this endpoint - the contract audit entries differ from consent records).

export interface AuditLogEntry {
  id: string;
  action: string;
  entity_type: string;
  entity_id: string | null;
  meta: Record<string, unknown> | null;
  created_at: string;
}

export function useAuditLog() {
  return useQuery({
    queryKey: ['compliance', 'audit'],
    queryFn: () =>
      client
        .get<ApiResponse<AuditLogEntry[]>>('/compliance/audit')
        .then((r) => r.data),
    staleTime: 30_000,
  });
}
