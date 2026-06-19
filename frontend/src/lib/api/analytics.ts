import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Analytics API stub (docs/api/analytics.md). Implemented in Sprint 1 (user
// contour) and Sprint 2 (admin contour).

export interface KpiCard {
  label: string;
  value: number;
}

export interface OverviewData {
  kpis: KpiCard[];
}

export const analyticsApi = {
  myOverview: (period: string) =>
    client.get<ApiResponse<OverviewData>>('/analytics/me/overview', { params: { period } }),
};
