import { client } from './core/client';
import type { ApiResponse } from './core/types';

export type CoverTone = 'business' | 'friendly' | 'brief';
export type FollowupMode = 'suggest' | 'auto';
export type AutopilotRunMode = 'preview' | 'draft' | 'send';
// Pipeline strategy: no-AI algorithmic / AI screening / AI resume tailored per vacancy.
export type EngineMode = 'algorithmic' | 'ai_screening' | 'ai_tailored_resume';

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
  engine_mode: EngineMode;
  include_keywords: string[];
  exclude_keywords: string[];
  skip_tests: boolean;
  cover_template: string | null;
  autopilot_hh_resume_hash: string | null;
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

export type TaskStatus = 'active' | 'paused' | 'done';

export interface AutopilotTask {
  id: string;
  name: string;
  target_count: number;
  sent_count: number;
  status: TaskStatus;
  sources: string[];
  source_resumes: Record<string, string>;
  engine_mode: EngineMode;
  created_at: string;
  finished_at: string | null;
}

export interface CreateTaskPayload {
  name: string;
  target_count: number;
  sources: string[];
  source_resumes: Record<string, string>;
  engine_mode: EngineMode;
}

export interface PatchTaskPayload {
  name?: string;
  target_count?: number;
  status?: TaskStatus;
}

export const autopilotApi = {
  settings: () => client.get<ApiResponse<AutopilotSettings>>('/autopilot/settings'),

  tasks: () => client.get<ApiResponse<AutopilotTask[]>>('/autopilot/tasks'),
  createTask: (payload: CreateTaskPayload) =>
    client.post<ApiResponse<AutopilotTask>>('/autopilot/tasks', payload),
  patchTask: (id: string, payload: PatchTaskPayload) =>
    client.patch<ApiResponse<AutopilotTask>>(`/autopilot/tasks/${id}`, payload),
  deleteTask: (id: string) =>
    client.delete<ApiResponse<{ deleted: boolean }>>(`/autopilot/tasks/${id}`),

  updateSettings: (payload: UpdateAutopilotSettingsPayload) =>
    client.patch<ApiResponse<AutopilotSettings>>('/autopilot/settings', payload),

  run: (payload: AutopilotRunPayload) =>
    client.post<ApiResponse<AutopilotRunResult>>('/autopilot/run', payload),

  status: () => client.get<ApiResponse<AutopilotStatus>>('/autopilot/status'),

  log: () => client.get<ApiResponse<AutopilotLogEntry[]>>('/autopilot/log'),
};
