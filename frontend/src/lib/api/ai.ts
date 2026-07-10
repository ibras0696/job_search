import { client } from './core/client';
import type { ApiResponse } from './core/types';

// AI API stub (docs/api/ai.md). Implemented in Sprint 1.

export interface MatchResult {
  score: number;
  explanation: Record<string, unknown>;
}

export interface UserAiLimitSettings {
  enabled: boolean;
  daily_calls: number;
  daily_input_chars: number;
  daily_output_chars: number;
  has_user_llm_key: boolean;
}

export type UserAiLimitSettingsPatch = Partial<Omit<UserAiLimitSettings, 'has_user_llm_key'>>;

export const aiApi = {
  match: (resumeId: string, vacancyId: string) =>
    client.post<ApiResponse<MatchResult>>('/ai/match', { resumeId, vacancyId }),
  coverLetter: (resumeId: string, vacancyId: string, tone?: string) =>
    client.post<ApiResponse<{ text: string }>>('/ai/cover-letter', { resumeId, vacancyId, tone }),
  limits: () =>
    client.get<ApiResponse<UserAiLimitSettings>>('/ai/limits'),
  updateLimits: (payload: UserAiLimitSettingsPatch) =>
    client.patch<ApiResponse<UserAiLimitSettings>>('/ai/limits', payload),
};
