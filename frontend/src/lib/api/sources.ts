import { client } from './core/client';
import type { ApiResponse } from './core/types';

// Sources API -- wired to the LIVE backend contract captured in API_CONTRACT.md.
// GET /api/v1/sources returns the static catalog of job platforms.

export interface SourceCapabilities {
  can_read: boolean;
  can_apply: boolean;
  requires_oauth: boolean;
  rate_limit_per_min: number;
}

export interface SourceOnboarding {
  auth_type: string;
  setup_url: string | null;
  docs_url: string | null;
  required_fields: string[];
  instructions: string | null;
}

export interface Source {
  name: string;
  capabilities: SourceCapabilities;
  onboarding: SourceOnboarding;
}

// Backward-compatible alias -- index.ts re-exports SourceInfo by name.
/** @deprecated use Source */
export type SourceInfo = Source;

export const sourcesApi = {
  list: () => client.get<ApiResponse<Source[]>>('/sources'),
};
