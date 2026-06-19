import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Sources API stub (docs/api/sources.md). Implemented in Sprint 1.

export interface SourceInfo {
  name: string;
  canRead: boolean;
  canApply: boolean;
  requiresOauth: boolean;
  connected: boolean;
}

export const sourcesApi = {
  list: () => client.get<ApiResponse<SourceInfo[]>>('/sources'),
};
