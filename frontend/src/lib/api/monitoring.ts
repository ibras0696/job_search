import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Monitoring API - health of the autonomous agents (auto-apply clicker, AI
// screening/cover-letter agent, status-sync). Wired to live endpoints:
// GET /monitoring/overview
// GET /monitoring/runs
// GET /monitoring/runs/:id
// GET /monitoring/ai

export interface AiTaskStat {
  task: string;
  calls: number;
  ok_rate: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  tokens_in: number;
  tokens_out: number;
}

export interface ClickerHealth {
  runs_7d: number;
  sent_today: number;
  sent_7d: number;
  success_rate: number;
  last_run_at: string | null;
  last_run_status: string | null;
  top_skip_reasons: Record<string, number>;
}

export interface ScreeningHealth {
  kept: number;
  rejected: number;
  keep_rate: number;
}

export interface AiHealth {
  calls_today: number;
  calls_7d: number;
  ok_rate: number;
  p50_latency_ms: number;
  p95_latency_ms: number;
  tokens_in_7d: number;
  tokens_out_7d: number;
  by_task: AiTaskStat[];
  top_errors: Record<string, number>;
}

export interface SessionHealth {
  status: 'ok' | 'expired' | 'unknown';
  last_ok_at: string | null;
  last_failed_at: string | null;
}

export interface MonitoringOverview {
  clicker: ClickerHealth;
  screening: ScreeningHealth;
  ai: AiHealth;
  session: SessionHealth;
}

export interface AgentRun {
  id: string;
  kind: string;
  trigger: string;
  status: string;
  started_at: string;
  finished_at: string | null;
  duration_ms: number;
  searched: number;
  screened_kept: number;
  screened_rejected: number;
  sent: number;
  skipped: number;
  failed: number;
  breakdown: Record<string, unknown>;
  error: string | null;
}

export interface AgentRunList {
  total: number;
  runs: AgentRun[];
}

export interface AiDayPoint {
  date: string;
  calls: number;
  errors: number;
  tokens_in: number;
  tokens_out: number;
  input_chars: number;
  output_chars: number;
}

export interface AiStats {
  by_task: AiTaskStat[];
  by_day: AiDayPoint[];
  top_errors: Record<string, number>;
}

export interface LiveEvent {
  id: string;
  ts: string;
  kind: string;
  stage: string;
  level: 'info' | 'warn' | 'error' | string;
  message: string;
  meta: Record<string, unknown>;
}

export interface RunsParams {
  kind?: string;
  limit?: number;
  offset?: number;
}

function buildQuery(params?: RunsParams): string {
  if (!params) return '';
  const qs = new URLSearchParams();
  if (params.kind) qs.set('kind', params.kind);
  if (params.limit != null) qs.set('limit', String(params.limit));
  if (params.offset != null) qs.set('offset', String(params.offset));
  const s = qs.toString();
  return s ? `?${s}` : '';
}

export const monitoringApi = {
  overview: () =>
    client.get<ApiResponse<MonitoringOverview>>('/monitoring/overview'),

  runs: (params?: RunsParams) =>
    client.get<ApiResponse<AgentRunList>>(`/monitoring/runs${buildQuery(params)}`),

  run: (id: string) =>
    client.get<ApiResponse<AgentRun>>(`/monitoring/runs/${id}`),

  ai: () =>
    client.get<ApiResponse<AiStats>>('/monitoring/ai'),

  liveRecent: (limit = 50) =>
    client.get<ApiResponse<LiveEvent[]>>('/monitoring/live/recent', { params: { limit } }),
};
