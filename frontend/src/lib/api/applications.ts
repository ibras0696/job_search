import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Applications API (docs/api/applications.md). Implemented in Sprint 1.

export type ApplicationStatus =
  | 'draft'
  | 'sent'
  | 'viewed'
  | 'replied'
  | 'invited'
  | 'rejected'
  | 'failed';

export interface ApplicationEvent {
  id: string;
  type: 'sent' | 'viewed' | 'replied' | 'invited' | 'rejected';
  occurred_at: string;
  payload: Record<string, unknown> | null;
}

export interface ApplicationMessage {
  id: string;
  direction: 'inbound' | 'outbound';
  author: string;
  body: string;
  received_at: string;
}

export interface ApplicationVacancy {
  id: string;
  title: string;
  company: string;
  company_initials: string;
  company_color: string;
  source: string;
}

export interface FollowupSettings {
  enabled: boolean;
  delay_days: number;
  max_followups: number;
  mode: 'suggest' | 'auto';
  tone: string;
}

export interface FollowupAttempt {
  id: string;
  attempt_no: number;
  status: 'drafted' | 'sent' | 'skipped';
  scheduled_for: string;
  sent_at: string | null;
  message_draft: string | null;
}

export interface Application {
  id: string;
  vacancyId: string;
  status: ApplicationStatus;
  sentAt: string | null;
}

export interface ApplicationDetail {
  id: string;
  vacancy: ApplicationVacancy;
  status: ApplicationStatus;
  cover_letter: string;
  events: ApplicationEvent[];
  messages: ApplicationMessage[];
  sent_at: string | null;
  followup_attempts: FollowupAttempt[];
}

export interface FunnelColumn {
  status: ApplicationStatus;
  count: number;
  items: ApplicationListItem[];
}

export interface ApplicationListItem {
  id: string;
  vacancy: ApplicationVacancy;
  status: ApplicationStatus;
  sent_at: string | null;
  match_score: number | null;
  source: string;
}

export interface FunnelData {
  columns: FunnelColumn[];
  totals: {
    sent: number;
    viewed: number;
    replied: number;
    invited: number;
  };
  conversions: {
    view_rate: number;
    reply_rate: number;
    invite_rate: number;
  };
}

export const applicationsApi = {
  list: (params?: { status?: ApplicationStatus; source?: string; page?: number }) =>
    client.get<ApiResponse<{ items: ApplicationListItem[]; total: number }>>('/applications', { params }),

  get: (id: string) =>
    client.get<ApiResponse<ApplicationDetail>>(`/applications/${id}`),

  funnel: () =>
    client.get<ApiResponse<FunnelData>>('/applications/funnel'),

  getFollowupSettings: () =>
    client.get<ApiResponse<FollowupSettings>>('/applications/followup-settings'),

  updateFollowupSettings: (data: Partial<FollowupSettings>) =>
    client.patch<ApiResponse<FollowupSettings>>('/applications/followup-settings', data),

  triggerFollowup: (id: string) =>
    client.post<ApiResponse<{ attempt_id: string; status: string; message_draft?: string }>>(
      `/applications/${id}/followup`,
    ),

  confirmFollowup: (id: string, attemptId: string) =>
    client.post<ApiResponse<{ sent_at: string; status: string }>>(
      `/applications/${id}/followup/${attemptId}/confirm`,
    ),
};
