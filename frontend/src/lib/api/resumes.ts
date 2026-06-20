import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Resumes API (docs/api/resumes.md). Endpoints: CRUD + parse + templates + export + ats-check + analyze.

export interface ResumeContacts {
  name: string;
  role: string;
  email: string;
  phone: string;
  location: string;
}

export interface ResumeExperience {
  id: string;
  title: string;
  company: string;
  period: string;
  location: string;
  description: string;
}

export interface ResumeParsed {
  contacts: ResumeContacts;
  skills: string[];
  experience: ResumeExperience[];
  education: string[];
}

export interface AtsIssue {
  severity: 'ok' | 'warn';
  text: string;
}

export interface ResumeSummary {
  id: string;
  title: string;
  version: number;
  is_active: boolean;
  ats_score: number | null;
  template: string;
  created_at: string;
}

export interface ResumeDetail extends ResumeSummary {
  parsed: ResumeParsed | null;
  ats_issues: AtsIssue[] | null;
  theme: Record<string, string> | null;
}

export interface ResumeTemplate {
  id: string;
  name: string;
  preview_url: string;
  themes: string[];
}

export interface AtsCheckResult {
  ats_score: number;
  issues: AtsIssue[];
}

export interface ExportPdfResult {
  url: string;
  expires_at: string;
}

export interface ResumeAnalysis {
  strengths: string[];
  improvements: string[];
}

export const resumesApi = {
  list: () =>
    client.get<ApiResponse<ResumeSummary[]>>('/resumes'),

  get: (id: string) =>
    client.get<ApiResponse<ResumeDetail>>(`/resumes/${id}`),

  create: (data: FormData) =>
    client.post<ApiResponse<{ id: string; title: string; version: number; created_at: string }>>('/resumes', data, {
      headers: { 'Content-Type': 'multipart/form-data' },
    }),

  update: (id: string, data: Partial<ResumeDetail>) =>
    client.patch<ApiResponse<ResumeDetail>>(`/resumes/${id}`, data),

  remove: (id: string) =>
    client.delete<ApiResponse<{ ok: boolean }>>(`/resumes/${id}`),

  parse: (id: string) =>
    client.post<ApiResponse<{ parsed: ResumeParsed }>>(`/resumes/${id}/parse`),

  templates: () =>
    client.get<ApiResponse<ResumeTemplate[]>>('/resumes/templates'),

  setTemplate: (id: string, template: string, theme?: Record<string, string>) =>
    client.patch<ApiResponse<ResumeSummary>>(`/resumes/${id}/template`, { template, theme }),

  exportPdf: (id: string, mode: 'pretty' | 'ats') =>
    client.post<ApiResponse<ExportPdfResult>>(`/resumes/${id}/export-pdf`, { mode }),

  atsCheck: (id: string) =>
    client.post<ApiResponse<AtsCheckResult>>(`/resumes/${id}/ats-check`),

  analyze: (id: string) =>
    client.post<ApiResponse<ResumeAnalysis>>(`/resumes/${id}/analyze`),
};
