import { useQuery } from '@tanstack/react-query';
import { analyticsApi } from '@/lib/api/analytics';
import { applicationsApi } from '@/lib/api/applications';

// Hook for GET /analytics/overview - dashboard KPI summary.
export function useDashboardOverview() {
  return useQuery({
    queryKey: ['analytics', 'overview'],
    queryFn: () => analyticsApi.overview().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// Hook for GET /applications/funnel - funnel counts for dashboard.
export function useDashboardFunnel() {
  return useQuery({
    queryKey: ['applications', 'funnel'],
    queryFn: () => applicationsApi.funnel().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}
