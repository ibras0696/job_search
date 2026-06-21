import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';
import type { ApplicationStage } from '@/lib/api/applications';

// Hook for GET /applications/{id} - application detail.
export function useApplicationDetail(id: string | null) {
  return useQuery({
    queryKey: ['applications', id],
    queryFn: () => applicationsApi.get(id!).then((r) => r.data),
    enabled: id !== null,
    staleTime: 30 * 1000,
  });
}

// Mutation for POST /applications/{id}/transition
export function useTransitionApplication() {
  const qc = useQueryClient();
  return useMutation({
    mutationFn: ({ id, target }: { id: string; target: ApplicationStage }) =>
      applicationsApi.transition(id, target).then((r) => r.data),
    onSuccess: (_data, { id }) => {
      void qc.invalidateQueries({ queryKey: ['applications', id] });
      void qc.invalidateQueries({ queryKey: ['applications', 'list'] });
      void qc.invalidateQueries({ queryKey: ['applications', 'funnel'] });
    },
  });
}
