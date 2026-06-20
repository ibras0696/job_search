import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Analytics API - wired to:
// GET /api/v1/analytics/me/overview   (docs/api/analytics.md)
// GET /api/v1/analytics/me/funnel
// GET /api/v1/analytics/me/by-platform

export interface KpiCard {
  label: string;
  value: number;
}

export interface OverviewData {
  kpis: KpiCard[];
  sent?: number;
  viewed?: number;
  replied?: number;
  invited?: number;
  rejected?: number;
  conversion_sent_replied?: number;
  avg_match_score?: number;
}

export interface FunnelStage {
  stage: string;
  count: number;
  conversion_from_prev: number;
}

export interface PlatformStat {
  source: string;
  sent: number;
  replied: number;
  response_rate: number;
}

export const analyticsApi = {
  myOverview: (period: string) =>
    client.get<ApiResponse<OverviewData>>('/analytics/me/overview', { params: { period } }),

  myFunnel: (period: string) =>
    client.get<ApiResponse<FunnelStage[]>>('/analytics/me/funnel', { params: { period } }),

  myByPlatform: (period: string) =>
    client.get<ApiResponse<PlatformStat[]>>('/analytics/me/by-platform', { params: { period } }),
};
