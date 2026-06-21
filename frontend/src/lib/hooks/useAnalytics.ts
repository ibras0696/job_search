import { useQuery } from '@tanstack/react-query';
import { analyticsApi } from '@/lib/api/analytics';

// Hook for GET /analytics/overview - KPI summary cards.
export function useAnalyticsOverview() {
  return useQuery({
    queryKey: ['analytics', 'overview'],
    queryFn: () => analyticsApi.overview().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// Hook for GET /analytics/funnel - funnel breakdown by stage.
export function useAnalyticsFunnel() {
  return useQuery({
    queryKey: ['analytics', 'funnel'],
    queryFn: () => analyticsApi.funnel().then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}
