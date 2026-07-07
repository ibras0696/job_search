import { client } from './core/client';
import type { ApiResponse } from './core/types';

export interface VacancyInsightsRequest {
  vacancy_title: string;
  vacancy_text: string;
  resume_id?: string;
}

export interface VacancyInsightsResult {
  key_requirements: string[];
  red_flags: string[];
  culture_signals: string[];
  fit_notes: string;
  model: string;
}

export const aiInsightsApi = {
  vacancyInsights: (data: VacancyInsightsRequest) =>
    client.post<ApiResponse<VacancyInsightsResult>>('/ai/vacancy-insights', data),
};
