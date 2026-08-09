import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Applications API - wired to live endpoints per API_CONTRACT.md.

export type ApplicationStage =
  | 'draft'
  | 'sent'
  | 'viewed'
  | 'replied'
  | 'invited'
  | 'rejected'
  | 'failed';

// Keep ApplicationStatus as alias so existing imports don't break.
export type ApplicationStatus = ApplicationStage;

// Shape returned by GET /applications and GET /applications/{id}
export interface Application {
  id: string;
  resume_id: string;
  vacancy_ref: string;
  vacancy_title: string | null;
  cover_letter: string | null;
  stage: ApplicationStage;
  external_ref: string | null;
  source: string | null;
}

// Shape returned by GET /applications/funnel
export interface ApplicationFunnelCounts {
  draft: number;
  sent: number;
  viewed: number;
  replied: number;
  invited: number;
  rejected: number;
  failed: number;
}

export interface ApplicationFunnelData {
  counts: ApplicationFunnelCounts;
  total: number;
}

// Shape returned by POST /applications/sync - funnel stages reconciled from the
// platform (hh.ru negotiation state: views / replies / invitations / rejections).
export interface StageChange {
  application_id: string;
  vacancy_title: string | null;
  from_stage: ApplicationStage;
  to_stage: ApplicationStage;
}

export interface StatusSyncResult {
  connected: boolean;
  checked: number;
  updated: number;
  changes: StageChange[];
}

export const applicationsApi = {
  list: () =>
    client.get<ApiResponse<Application[]>>('/applications'),

  get: (id: string) =>
    client.get<ApiResponse<Application>>(`/applications/${id}`),

  funnel: () =>
    client.get<ApiResponse<ApplicationFunnelData>>('/applications/funnel'),

  syncStatuses: () =>
    client.post<ApiResponse<StatusSyncResult>>('/applications/sync'),

  transition: (id: string, target: ApplicationStage) =>
    client.post<ApiResponse<Application>>(`/applications/${id}/transition`, { target }),

  create: (data: { resume_id: string; vacancy_ref: string; cover_letter?: string }) =>
    client.post<ApiResponse<Application>>('/applications', data),

  // End-to-end apply pipeline (cover letter -> source send -> funnel).
  apply: (data: ApplyPayload) =>
    client.post<ApiResponse<Application>>('/applications/apply', data),
};

export interface ApplyPayload {
  resume_id: string;
  source: string;
  vacancy_id: string;
  vacancy_title: string;
  vacancy_text: string;
  cover_letter?: string | null;
  auto_apply: boolean;
}
