import { client } from './core/client';
import type { ApiResponse } from './core/types';
import type { Credential } from './credentials';

// hh_web API - reverse-engineered hh.ru web session (docs/research/hh_web_api.md).
// NOT the official OAuth source (see /sources) - session is a pasted curl command.
// POST /hh-web/session                     REQ {raw} -> Credential
// GET  /hh-web/resumes                     -> {items: HhResumeSummary[]}
// POST /hh-web/resumes/select              REQ {resume_hash} -> Credential
// DELETE /hh-web/resumes/{hash}             -> {deleted: true}
// GET  /hh-web/chats                       -> {items: HhChatSummary[]}
// GET  /hh-web/chats/{id}                  -> HhChatDetail
// POST /hh-web/chats/{id}/messages         REQ {text} -> HhChatDetail
// POST /hh-web/applications/apply          REQ {vacancy_id, resume_hash, cover_letter?} -> HhApplyResult

export interface HhResumeSummary {
  id: string;
  title: string;
  hash: string;
}

export interface HhChatSummary {
  id: string;
  title: string | null;
  subtitle: string | null;
  unread_count: number;
  last_message_text: string | null;
  last_activity_time: string | null;
}

export interface HhChatMessage {
  id: string;
  text: string;
  creation_time: string | null;
  author_name: string | null;
  is_own: boolean;
}

export interface HhChatDetail {
  id: string;
  can_write: boolean;
  write_disabled_reason: string | null;
  messages: HhChatMessage[];
}

export interface ImportHhSessionPayload {
  raw: string;
  // Own resume id (last segment of hh.ru/resume/<id>) - stored in credential
  // meta so search/autopilot can auto-apply via the hh_web source without
  // asking for it again on every application.
  hh_resume_id?: string;
}

export interface HhApplyPayload {
  vacancy_id: string;
  resume_hash: string;
  cover_letter?: string;
}

export interface HhApplyResult {
  ok: boolean;
  needs_additional_info: boolean;
  detail: string | null;
}

export const hhWebApi = {
  importSession: (payload: ImportHhSessionPayload) =>
    client.post<ApiResponse<Credential>>('/hh-web/session', payload),

  listResumes: () =>
    client.get<ApiResponse<{ items: HhResumeSummary[] }>>('/hh-web/resumes'),

  selectResume: (resumeHash: string) =>
    client.post<ApiResponse<Credential>>('/hh-web/resumes/select', { resume_hash: resumeHash }),

  deleteResume: (resumeHash: string) =>
    client.delete<ApiResponse<{ deleted: boolean }>>(`/hh-web/resumes/${encodeURIComponent(resumeHash)}`),

  listChats: () =>
    client.get<ApiResponse<{ items: HhChatSummary[] }>>('/hh-web/chats'),

  getChat: (id: string) =>
    client.get<ApiResponse<HhChatDetail>>(`/hh-web/chats/${id}`),

  sendMessage: (id: string, text: string) =>
    client.post<ApiResponse<HhChatDetail>>(`/hh-web/chats/${id}/messages`, { text }),

  apply: (payload: HhApplyPayload) =>
    client.post<ApiResponse<HhApplyResult>>('/hh-web/applications/apply', payload),
};
