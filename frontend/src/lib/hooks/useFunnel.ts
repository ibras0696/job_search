import { useQuery } from '@tanstack/react-query';
import { applicationsApi } from '@/lib/api/applications';

// Hook for GET /applications/funnel - stage counts.
export function useFunnel() {
  return useQuery({
    queryKey: ['applications', 'funnel'],
    queryFn: () => applicationsApi.funnel().then((r) => r.data),
    staleTime: 30 * 1000,
  });
}

// Hook for GET /applications - full list for kanban grouping.
export function useApplicationsList() {
  return useQuery({
    queryKey: ['applications', 'list'],
    queryFn: () => applicationsApi.list().then((r) => r.data),
    staleTime: 30 * 1000,
  });
}
