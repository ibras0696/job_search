import { client } from './core/client';
import type { ApiResponse } from './core/types';

// AI-scored search against a resume (POST /search). Mirrors the live contract:
// the backend scores each listing from the chosen source against the resume.

export interface SearchPayload {
  resume_id: string;
  sources: string[];
  role?: string | null;
  stack: string[];
  salary_from?: number | null;
  location?: string | null;
  is_remote?: boolean | null;
  limit: number;
}

export interface SearchItem {
  source: string;
  external_id: string;
  title: string;
  company: string | null;
  url: string | null;
  salary_from: number | null;
  salary_to: number | null;
  currency: string | null;
  score: number;
  reasons: string[];
}

export interface SearchResult {
  resume_id: string;
  sources: string[];
  failed_sources: string[];
  total: number;
  items: SearchItem[];
}

export const searchApi = {
  run: (payload: SearchPayload) => client.post<ApiResponse<SearchResult>>('/search', payload),
};
