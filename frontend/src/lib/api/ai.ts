import { client } from './core/client';
import type { ApiResponse } from './core/types';

// AI API stub (docs/api/ai.md). Implemented in Sprint 1.

export interface MatchResult {
  score: number;
  explanation: Record<string, unknown>;
}

export const aiApi = {
  match: (resumeId: string, vacancyId: string) =>
    client.post<ApiResponse<MatchResult>>('/ai/match', { resumeId, vacancyId }),
  coverLetter: (resumeId: string, vacancyId: string, tone?: string) =>
    client.post<ApiResponse<{ text: string }>>('/ai/cover-letter', { resumeId, vacancyId, tone }),
};
