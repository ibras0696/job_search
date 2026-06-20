import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';
import type { FollowupSettings } from '@/lib/api/applications';

// Hook for GET /api/v1/applications/{id} - full application detail.
export function useApplicationDetail(id: string | null) {
  return useQuery({
    queryKey: ['applications', id],
    queryFn: () => applicationsApi.get(id!).then((r) => r.data?.data ?? null),
    enabled: id !== null,
    staleTime: 30 * 1000,
  });
}

// Hook for GET /api/v1/applications/followup-settings
export function useFollowupSettings() {
  return useQuery({
    queryKey: ['applications', 'followup-settings'],
    queryFn: () => applicationsApi.getFollowupSettings().then((r) => r.data?.data ?? null),
    staleTime: 5 * 60 * 1000,
  });
}

// Mutation for PATCH /api/v1/applications/followup-settings
export function useUpdateFollowupSettings() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: (data: Partial<FollowupSettings>) =>
      applicationsApi.updateFollowupSettings(data).then((r) => r.data?.data ?? null),
    onSuccess: () => {
      void qc.invalidateQueries({ queryKey: ['applications', 'followup-settings'] });
    },
  });
}

// Mutation for POST /api/v1/applications/{id}/followup/{attemptId}/confirm
export function useConfirmFollowup() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, attemptId }: { id: string; attemptId: string }) =>
      applicationsApi.confirmFollowup(id, attemptId).then((r) => r.data?.data ?? null),
    onSuccess: (_data, { id }) => {
      void qc.invalidateQueries({ queryKey: ['applications', id] });
    },
  });
}
