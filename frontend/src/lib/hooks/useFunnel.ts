import { useQuery } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';

// Hook for GET /api/v1/applications/funnel - kanban funnel data.
export function useFunnel() {
  return useQuery({
    queryKey: ['applications', 'funnel'],
    queryFn: () => applicationsApi.funnel().then((r) => r.data?.data ?? null),
    staleTime: 30 * 1000,
  });
}

// Hook for GET /api/v1/applications - list with optional status filter.
export function useApplicationsList(status?: string) {
  return useQuery({
    queryKey: ['applications', 'list', status],
    queryFn: () =>
      applicationsApi
        .list(status ? { status: status as import('@/lib/api/applications').ApplicationStatus } : undefined)
        .then((r) => r.data?.data?.items ?? []),
    staleTime: 30 * 1000,
  });
}
