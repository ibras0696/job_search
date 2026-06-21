import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Analytics API - wired to live endpoints per API_CONTRACT.md:
// GET /analytics/overview
// GET /analytics/funnel

export interface OverviewData {
  total_applications: number;
  responses: number;
  response_rate: number;
  active_searches: number;
}

export interface FunnelStage {
  stage: string;
  count: number;
  conversion_rate: number;
}

export interface AnalyticsFunnelData {
  total: number;
  stages: FunnelStage[];
  sent_to_replied: number;
  replied_to_invited: number;
}

export const analyticsApi = {
  overview: () =>
    client.get<ApiResponse<OverviewData>>('/analytics/overview'),

  funnel: () =>
    client.get<ApiResponse<AnalyticsFunnelData>>('/analytics/funnel'),
};
