import { useQuery } from '@tanstack/react-query';
import { analyticsApi } from '@/lib/api/analytics';

// Hook for GET /api/v1/analytics/me/overview - KPI summary cards.

export function useAnalyticsOverview(period = 'month') {
  return useQuery({
    queryKey: ['analytics', 'me', 'overview', period],
    queryFn: () => analyticsApi.myOverview(period).then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}

// Hook for GET /api/v1/analytics/me/funnel - funnel breakdown by stage.

export function useAnalyticsFunnel(period = 'month') {
  return useQuery({
    queryKey: ['analytics', 'me', 'funnel', period],
    queryFn: () => analyticsApi.myFunnel(period).then((r) => r.data),
    staleTime: 5 * 60 * 1000,
  });
}
