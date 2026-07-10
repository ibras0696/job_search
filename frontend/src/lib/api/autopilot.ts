import { client } from './core/client';
import type { ApiResponse } from './core/types';

export type CoverTone = 'business' | 'friendly' | 'brief';
export type FollowupMode = 'suggest' | 'auto';
export type AutopilotRunMode = 'preview' | 'draft' | 'send';

export interface AutopilotSettings {
  enabled: boolean;
  resume_id: string | null;
  role: string | null;
  salary_from: number | null;
  location: string | null;
  experience: string | null;
  preferences: string | null;
  stack: string[];
  remote_only: boolean;
  daily_limit: number;
  cover_tone: CoverTone;
  sources: string[];
  followup_enabled: boolean;
  followup_days: number;
  followup_max_attempts: number;
  followup_mode: FollowupMode;
}

export type UpdateAutopilotSettingsPayload = Partial<AutopilotSettings>;

export interface AutopilotRunPayload {
  mode: AutopilotRunMode;
  limit?: number;
}

export interface AutopilotCandidate {
  source: string;
  external_id: string;
  title: string;
  company: string | null;
  url: string | null;
  score: number;
  reasons: string[];
}

export interface AutopilotSkipped {
  source: string;
  external_id: string;
  vacancy_ref: string;
  reason: string;
}

export interface AutopilotApplicationResult {
  source: string;
  external_id: string;
  vacancy_ref: string;
  action: string;
  application_id: string | null;
  stage: string | null;
}

export interface AutopilotRunResult {
  candidates: AutopilotCandidate[];
  applications: AutopilotApplicationResult[];
  skipped: AutopilotSkipped[];
}

export type FunnelStage = 'draft' | 'sent' | 'viewed' | 'replied' | 'invited' | 'rejected' | 'failed';

export interface AutopilotStatus {
  enabled: boolean;
  daily_limit: number;
  sent_today: number;
  remaining_today: number;
  applied_total: number;
  by_stage: Record<string, number>;
  last_application_at: string | null;
}

export interface AutopilotLogEntry {
  id: string;
  vacancy_ref: string;
  vacancy_title: string | null;
  stage: FunnelStage;
  external_ref: string | null;
  created_at: string;
}

export const autopilotApi = {
  settings: () => client.get<ApiResponse<AutopilotSettings>>('/autopilot/settings'),

  updateSettings: (payload: UpdateAutopilotSettingsPayload) =>
    client.patch<ApiResponse<AutopilotSettings>>('/autopilot/settings', payload),

  run: (payload: AutopilotRunPayload) =>
    client.post<ApiResponse<AutopilotRunResult>>('/autopilot/run', payload),

  status: () => client.get<ApiResponse<AutopilotStatus>>('/autopilot/status'),

  log: () => client.get<ApiResponse<AutopilotLogEntry[]>>('/autopilot/log'),
};
