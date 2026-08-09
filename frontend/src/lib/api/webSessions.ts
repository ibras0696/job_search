import { client } from './core/client';
import type { ApiResponse } from './core/types';
import type { Credential } from './credentials';

// Generic web-session onboarding across cookie-session sources (hh_web / superjob).
// POST /web-sessions/{source}/session   REQ {raw, resume_id?} -> Credential
// The pasted curl is parsed server-side; `resume_id` is the owner's resume id on
// that source (hh hash / SuperJob numeric id), stored so autopilot can auto-apply.
export interface ConnectWebSessionPayload {
  raw: string;
  resume_id?: string;
}

export interface SjResume {
  id: string;
  position: string;
}

// Chat shapes are shared with hh (same backend contract) - see SessionMessenger.
export interface SjChatSummary {
  id: string;
  title: string | null;
  subtitle: string | null;
  unread_count: number;
  last_message_text: string | null;
  last_activity_time: string | null;
}

export interface SjChatMessage {
  id: string;
  text: string;
  creation_time: string | null;
  author_name: string | null;
  is_own: boolean;
}

export interface SjChatDetail {
  id: string;
  can_write: boolean;
  write_disabled_reason: string | null;
  messages: SjChatMessage[];
}

export const webSessionsApi = {
  connect: (source: string, payload: ConnectWebSessionPayload) =>
    client.post<ApiResponse<Credential>>(
      `/web-sessions/${encodeURIComponent(source)}/session`,
      payload,
    ),

  superjobResumes: () =>
    client.get<ApiResponse<{ items: SjResume[] }>>('/web-sessions/superjob/resumes'),

  superjobSelectResume: (resumeId: string) =>
    client.post<ApiResponse<Credential>>('/web-sessions/superjob/resumes/select', {
      resume_id: resumeId,
    }),

  superjobChats: () =>
    client.get<ApiResponse<{ items: SjChatSummary[] }>>('/web-sessions/superjob/chats'),

  superjobChat: (id: string) =>
    client.get<ApiResponse<SjChatDetail>>(`/web-sessions/superjob/chats/${id}`),

  superjobSendMessage: (id: string, text: string) =>
    client.post<ApiResponse<SjChatDetail>>(`/web-sessions/superjob/chats/${id}/messages`, {
      text,
    }),
};
