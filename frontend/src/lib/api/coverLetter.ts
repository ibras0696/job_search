import { client } from './core/client';
import type { ApiResponse } from './core/types';

// POST /ai/cover-letter (TZ §5.4, §24.3) - resume content from resume_id OR
// inline resume_text (exactly one), scored against a vacancy title + text.

export interface CoverLetterRequest {
  resume_id?: string;
  resume_text?: string;
  vacancy_title: string;
  vacancy_text: string;
}

export interface CoverLetterResult {
  text: string;
  model: string;
}

export const coverLetterApi = {
  generate: (data: CoverLetterRequest) =>
    client.post<ApiResponse<CoverLetterResult>>('/ai/cover-letter', data),
};
