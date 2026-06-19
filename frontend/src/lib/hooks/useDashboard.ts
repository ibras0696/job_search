import { useQuery } from '@tanstack/react-query';
import { analyticsApi } from '@/lib/api/analytics';

// Hook for GET /api/v1/analytics/me/overview — dashboard KPIs.

export function useDashboardOverview(period = 'week') {
  return useQuery({
    queryKey: ['analytics', 'overview', period],
    queryFn: () => analyticsApi.myOverview(period).then((r) => r.data),
    // Stale after 5 min — dashboard data need not be real-time.
    staleTime: 5 * 60 * 1000,
  });
}
