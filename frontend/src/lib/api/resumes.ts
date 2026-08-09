import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Resumes API -- wired to the LIVE backend contract captured in API_CONTRACT.md.
// GET/POST/PATCH/DELETE /api/v1/resumes + POST /api/v1/resumes/{id}/analyze.

export interface Resume {
  id: string;
  title: string;
  source_kind: 'upload' | 'text';
  file_ref: string | null;
  raw_text: string | null;
  meta: Record<string, unknown> | null;
  is_default: boolean;
}

export interface ResumeAnalysis {
  id: string;
  model: string;
  fields: Record<string, unknown>;
}

export interface CreateResumePayload {
  title: string;
  source_kind: 'upload' | 'text';
  file_ref?: string;
  raw_text?: string;
  meta?: Record<string, unknown>;
  is_default?: boolean;
}

export interface UpdateResumePayload {
  title?: string;
  raw_text?: string;
  file_ref?: string;
  meta?: Record<string, unknown>;
  is_default?: boolean;
}

export interface AuthorResumePayload {
  free_text: string;
  resume_id?: string;
  title?: string;
}

export interface ResumePlatformStatus {
  name: string;
  label: string;
  can_read: boolean;
  can_write: boolean;
  connected: boolean;
}

export interface PlatformExperience { title: string; company: string; period: string; location: string; description: string }
export interface PlatformResumeView {
  platform: string;
  label: string;
  hash: string | null;
  title: string;
  role: string;
  skills: string[];
  experience: PlatformExperience[];
  education: Record<string, string>[];
  experience_years: number;
}

export interface PlatformResumeRef { hash: string; title: string }

export interface PlatformPushResult { ok: boolean; hash: string | null; detail: string | null }

// Backward-compatible type aliases -- index.ts re-exports these names;
// other agents' pages may import them by name. Do not remove.
/** @deprecated use Resume */
export type ResumeSummary = Resume;
/** @deprecated use Resume */
export type ResumeDetail = Resume;
/** @deprecated no parsed fields endpoint; use raw_text */
export type ResumeContacts = Record<string, string>;
/** @deprecated no parsed fields endpoint; use raw_text */
export interface ResumeParsed { contacts: ResumeContacts; skills: string[]; experience: ResumeExperience[]; education: string[] }
/** @deprecated no parsed fields endpoint; use raw_text */
export interface ResumeExperience { id: string; title: string; company: string; period: string; location: string; description: string }
/** @deprecated no /resumes/templates endpoint */
export interface ResumeTemplate { id: string; name: string; preview_url: string; themes: string[] }
/** @deprecated no /resumes/{id}/ats-check endpoint */
export interface AtsIssue { severity: 'ok' | 'warn'; text: string }
/** @deprecated no /resumes/{id}/ats-check endpoint */
export interface AtsCheckResult { ats_score: number; issues: AtsIssue[] }

export const resumesApi = {
  list: () =>
    client.get<ApiResponse<Resume[]>>('/resumes'),

  get: (id: string) =>
    client.get<ApiResponse<Resume>>(`/resumes/${id}`),

  create: (data: CreateResumePayload) =>
    client.post<ApiResponse<Resume>>('/resumes', data),

  update: (id: string, data: UpdateResumePayload) =>
    client.patch<ApiResponse<Resume>>(`/resumes/${id}`, data),

  remove: (id: string) =>
    client.delete<ApiResponse<Record<string, never>>>(`/resumes/${id}`),

  analyze: (id: string) =>
    client.post<ApiResponse<ResumeAnalysis>>(`/resumes/${id}/analyze`),

  author: (data: AuthorResumePayload) =>
    client.post<ApiResponse<Resume>>('/resumes/author', data),

  listPlatforms: () =>
    client.get<ApiResponse<ResumePlatformStatus[]>>('/resumes/platforms'),

  listPlatformResumes: (name: string) =>
    client.get<ApiResponse<PlatformResumeRef[]>>(`/resumes/platforms/${name}/resumes`),

  pullPlatform: (name: string, resume_hash?: string) =>
    client.post<ApiResponse<PlatformResumeView>>(`/resumes/platforms/${name}/pull`, { resume_hash }),

  importPlatform: (name: string, resume_id?: string, resume_hash?: string) =>
    client.post<ApiResponse<Resume>>(`/resumes/platforms/${name}/import`, { resume_id, resume_hash }),

  pushPlatform: (name: string, resume_id?: string, resume_hash?: string) =>
    client.post<ApiResponse<PlatformPushResult>>(`/resumes/platforms/${name}/push`, { resume_id, resume_hash }),
};
