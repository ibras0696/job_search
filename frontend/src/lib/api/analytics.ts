import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Analytics API - wired to live endpoints per API_CONTRACT.md:
// GET /analytics/overview
// GET /analytics/funnel
// GET /analytics/timeseries
// GET /analytics/by-platform

export interface OverviewData {
  total_applications: number;
  responses: number;
  response_rate: number;
  active_searches: number;
  // Fractional change of the last 30 days vs the 30 before (0.25 = +25%).
  applications_delta: number;
  responses_delta: number;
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

export interface TimeseriesPoint {
  date: string;
  sent: number;
  replied: number;
}

export interface TimeseriesData {
  points: TimeseriesPoint[];
}

export interface PlatformStat {
  source: string;
  total: number;
  replies: number;
  reply_rate: number;
}

export interface ByPlatformData {
  platforms: PlatformStat[];
}

export const analyticsApi = {
  overview: () =>
    client.get<ApiResponse<OverviewData>>('/analytics/overview'),

  funnel: () =>
    client.get<ApiResponse<AnalyticsFunnelData>>('/analytics/funnel'),

  timeseries: (days = 30) =>
    client.get<ApiResponse<TimeseriesData>>(`/analytics/timeseries?days=${days}`),

  byPlatform: () =>
    client.get<ApiResponse<ByPlatformData>>('/analytics/by-platform'),
};
